import psycopg2
from psycopg2.extras import execute_values
import pandas as pd
import numpy as np
from typing import Optional, List, Tuple, Any
from contextlib import contextmanager
import logging

from ..config import settings

# Set up logger for this module
logger = logging.getLogger(__name__)

class TimescaleConnector:
    """
    Abstraction for TimescaleDB with support for multiple asset tables.
    """
    
    def __init__(
            self
        ):
        self.host = settings.DB_CONFIG["host"]
        self.port = settings.DB_CONFIG["port"]
        self.database = settings.DB_CONFIG["database"]
        self.user = settings.DB_CONFIG["user"]
        self.password = settings.DB_CONFIG["password"]
        self._conn = None

    def _get_connection(self):
        if self._conn is None or self._conn.closed:
            self._conn = psycopg2.connect(
                host=self.host, port=self.port, database=self.database,
                user=self.user, password=self.password
            )
            self._conn.autocommit = False
        return self._conn

    @contextmanager
    def _get_cursor(self):
        conn = self._get_connection()
        cur = conn.cursor()
        try:
            yield cur
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cur.close()

    def _ensure_utc(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Guarantees that the time column is timezone-aware UTC.
        If it's naive, we force it to UTC (and print a warning).
        """
        # Convert to pandas datetime (handles strings, ints, etc.)
        df["time"] = pd.to_datetime(df["time"])
        
        # Check if it's naive (no timezone)
        if df["time"].dt.tz is None:
            logger.warning(f"WARNING: Time column is naive. Assuming UTC to prevent corruption.")
            df["time"] = df["time"].dt.tz_localize('UTC')
        else:
            # If it's aware, just convert to UTC
            df["time"] = df["time"].dt.tz_convert('UTC')
        
        return df

    # ------------------------------------------------------------
    # SCHEMA INITIALIZATION
    # ------------------------------------------------------------
    def initialize_schema(self):
        with self._get_cursor() as cur:
            logger.debug("Initializing scheme...")
            
            # 1. Enable TimescaleDB (idempotent)
            cur.execute("CREATE EXTENSION IF NOT EXISTS timescaledb;")

            # --- SAFE: ETF TABLE ---
            # Creates the table ONLY if it doesn't exist (preserves existing data)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS etf_prices (
                    symbol VARCHAR(10) NOT NULL,
                    time TIMESTAMPTZ NOT NULL,
                    price DECIMAL(20, 8)
                );
            """)
            
            # Convert to hypertable ONLY if it isn't already one (idempotent)
            cur.execute("""
                SELECT create_hypertable('etf_prices', 'time', 
                                        chunk_time_interval => INTERVAL '1 day',
                                        if_not_exists => TRUE);
            """)
            
            # Add unique constraint safely (PostgreSQL throws error if already exists, so we catch it)
            try:
                cur.execute("ALTER TABLE etf_prices ADD UNIQUE (symbol, time);")
            except psycopg2.errors.DuplicateTable:
                pass  # Constraint already exists, move on
            
            # Add index safely (PostgreSQL's IF NOT EXISTS is only available in newer versions)
            cur.execute("CREATE INDEX IF NOT EXISTS idx_etf_symbol_time ON etf_prices (symbol, time DESC);")

            # --- SAFE: TREASURY TABLE ---
            cur.execute("""
                CREATE TABLE IF NOT EXISTS treasury_yields (
                    symbol VARCHAR(10) NOT NULL,
                    time TIMESTAMPTZ NOT NULL,
                    maturity_years DECIMAL(5, 2),
                    yield_percent DECIMAL(10, 6) NOT NULL
                );
            """)
            
            cur.execute("""
                SELECT create_hypertable('treasury_yields', 'time', 
                                        chunk_time_interval => INTERVAL '1 day',
                                        if_not_exists => TRUE);
            """)
            
            try:
                cur.execute("ALTER TABLE treasury_yields ADD UNIQUE (symbol, time);")
            except psycopg2.errors.DuplicateTable:
                pass
            
            cur.execute("CREATE INDEX IF NOT EXISTS idx_treasury_symbol_time ON treasury_yields (symbol, time DESC);")

            # Done
            logger.debug("Schema migration complete. All existing data preserved.")
        
    # ------------------------------------------------------------
    # INGESTION METHODS (With explicit routing)
    # ------------------------------------------------------------
    def ingest_etf(self, df: pd.DataFrame):
        """Ingest ETF Price data"""
        if df.empty:
            return
        
        required = ['symbol', 'time', 'price']
        for col in required:
            if col not in df.columns:
                raise ValueError(f"ETF DataFrame missing: {col}")

        # Ensure UTC is used
        df = self._ensure_utc(df)

        # Append
        tuples = list(df.itertuples(index=False, name=None))
        
        with self._get_cursor() as cur:
            sql = """
                INSERT INTO etf_prices (symbol, time, price)
                VALUES %s
                ON CONFLICT (symbol, time) DO UPDATE SET
                    price = EXCLUDED.price;
            """
            execute_values(cur, sql, tuples, page_size=1000)
            logger.debug(f"Upserted {len(tuples)} rows into 'etf_prices'.")

    def ingest_treasury(self, df: pd.DataFrame):
        """Ingest Treasury yield data into the 'treasury_yields' table."""
        if df.empty:
            return
        
        required = ['symbol', 'time', "maturity_years", 'yield_percent']
        for col in required:
            if col not in df.columns:
                raise ValueError(f"Treasury DataFrame missing: {col}")

        # Ensure UTC is used
        df = self._ensure_utc(df)

        # Append
        tuples = list(df.itertuples(index=False, name=None))
        
        with self._get_cursor() as cur:
            sql = """
                INSERT INTO treasury_yields (symbol, time, maturity_years, yield_percent)
                VALUES %s
                ON CONFLICT (symbol, time) DO UPDATE SET
                    maturity_years = EXCLUDED.maturity_years,
                    yield_percent = EXCLUDED.yield_percent;
            """
            execute_values(cur, sql, tuples, page_size=1000)
            logger.debug(f"Upserted {len(tuples)} rows into 'treasury_yields'.")

    # ------------------------------------------------------------
    # GENERIC QUERY METHOD (Works on both tables)
    # ------------------------------------------------------------
    def query_to_dataframe(self, query: str, params: Optional[Tuple] = None) -> pd.DataFrame:
        with self._get_cursor() as cur:
            cur.execute(query, params)
            if cur.description is None:
                return pd.DataFrame()
            rows = cur.fetchall()
            columns = [desc[0] for desc in cur.description]
            return pd.DataFrame(rows, columns=columns)

    def close(self):
        if self._conn and not self._conn.closed:
            self._conn.close()
            logger.info("Connection closed.")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
    
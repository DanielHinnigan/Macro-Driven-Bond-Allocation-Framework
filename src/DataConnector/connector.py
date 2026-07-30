import numpy as np
from typing import Optional, Dict, List
import logging
import threading
import time

from .yfinance_connector import YFinanceConnector
from .db_connector import TimescaleConnector
from .fred_connector import FREDConnector

# Set up logger for this module
logger = logging.getLogger(__name__)

class Connector:
    """
    High-level data connector for real-time connection abstracting away data connections to the individual data vendors

    Responsible for sourcing:
        - Daily Treasury yields (DGS1, DGS2, DGS5, DGS7, DGS10, DGS30) from FRED
        - Fetch TLT, IEF, HYG daily prices from Yahoo Finance.
    """
    def __init__(
        self,
        tickers: Optional[List[str]] = None
    ):
        # Connectors
        self._sql_connector = TimescaleConnector()
        self._etf_connector = YFinanceConnector(tickers)
        self._fred_connector = FREDConnector()

        # Threads
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._interval_ms = 10_000
        self._stop_event = threading.Event() # Used for closing the instance


    # ================================================================
    #   MAIN INTERFACE FUNCTIONS
    # ================================================================
    
    def start(self, interval_ms: Optional[int] = None):
        """
        Starts the connector. 
        Database is initialized and the background thread fetching ETF prices and yield curves
        is initialized.

        Args:
            interval_ms: If given, set the update timer to interval_ms.
            Otherwise, use 10_000 ms.
        """
        # Update internal parameters
        if interval_ms:
            self._interval_ms = interval_ms

        # Start various connectors
        self._sql_connector.initialize_schema()
        self._start_background_thread()

    def close(self):
        """
        Stops the connector by closing down the background thread.
        """
        self._stop_background_thread()

    # ================================================================
    #   THREAD FUNCTIONS
    # ================================================================

    def _start_background_thread(self):
        if self._thread and self._thread.is_alive():
            logger.info("Background calibration already running.")
            return

        # Start thread
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._main_loop, daemon=True)     
        self._thread.start()
        logger.info("Background thread started")


    def _stop_background_thread(self):
        if not self._thread:
            logger.info("No background calibration thread running.")
            return

        # Stop thread
        self._stop_event.set()
        self._thread.join(timeout=10.) # Give 1 minute for the thread to stop

        # Check if the thread is alive
        if self._thread.is_alive():
            logger.warning("""
            Thread did not close within a 1 minute time interval.
            The thread reference is kept to prevent a new thread from being started.
            """)
        else:
            self._thread = None
            logger.info("Background thread stopped.")


    # ================================================================
    #   MAIN INTERNAL LOOP
    # ================================================================

    def _main_loop(self):
        while not self._stop_event.is_set():
            # Fetch & Update Prices
            prices = self._etf_connector.fetch_etf_prices()
            self._sql_connector.ingest_etf(prices)

            # Check stop condition between long operations
            if self._stop_event.is_set():
                break

            # Fetch & Update Yield Curve
            yields = self._fred_connector.get_yield_curves()

            if not yields.empty:
                logger.info("Valid yields")
                self._sql_connector.ingest_treasury(yields)

            # Wait (or stop if close() is called)
            if self._stop_event.wait(timeout=self._interval_ms/1000.0):
                break
import numpy as np
from typing import Optional, Dict, List

from .yfinance_connector import YFinanceConnector
from .db_connector import  TimescaleConnector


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
        self.sql_connector = TimescaleConnector()
        self._etf_connector = YFinanceConnector(tickers)
        
        return

    # ================================================================
    #   MAIN INTERFACE FUNCTIONS
    # ================================================================
    
    def start(self):
        self.sql_connector.initialize_schema()
        self._start_background_thread()

    def close(self):
        self._stop_background_thread()

    # ================================================================
    #   THREAD FUNCTIONS
    # ================================================================

    def _start_background_thread(self):
        self._main_loop()
        pass

    def _stop_background_thread(self):
        pass

    # ================================================================
    #   MAIN INTERNAL LOOP
    # ================================================================

    def _main_loop(self):
        #self._fetch_treasury_yields() to be implemented

        # Fetch & Update Prices
        prices = self._etf_connector.fetch_etf_prices()
        self.sql_connector.ingest_etf(prices)
        print("done")


        return

    # ================================================================
    #   SQL INTERNAL FUNCTIONS
    # ================================================================

    def _establish_sql_connection(self):
        pass

    # ================================================================
    #   SOURCING INTERNAL FUNCTIONS
    # ================================================================
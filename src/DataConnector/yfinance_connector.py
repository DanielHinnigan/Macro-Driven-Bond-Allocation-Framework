import yfinance as yf
import numpy as np
import pandas as pd
from typing import Optional, Dict, List, Any
from datetime import datetime
from zoneinfo import ZoneInfo
import time

from ..config import settings

class YFinanceConnector():
    def __init__(
            self,
            tickers: Optional[List[str]] = None
        ):
        self._tickers = None
        if tickers == None:
            self._tickers = [yf.Ticker(t) for t in settings.ETF]
        else:
            self.set_tickers(tickers)

        # Internal variables
        self._last_time = datetime.now()
        self._UPDATE_RATE = 1_000 # ms

    def fetch_etf_prices(self) -> pd.DataFrame:
        """Returns live prices."""
        prices = []
        for t in self._tickers:
            # Wait until ready for next update
            time_diff = self._ready_for_update()
            if time_diff > 0:
                time.sleep(time_diff)

            # Fetch new price
            prices.append({
                "symbol": t.ticker,
                "time": datetime.now(ZoneInfo("UTC")),
                "price": self._get_etf_price(ticker=t)
            })

        # Convert to data frame
        df = pd.DataFrame(prices)
        df["time"] = pd.to_datetime(df["time"])
        return df
            
    def set_tickers(self, tickers: List[str]) -> None:
        """Set tickers used for ETF."""
        self._tickers = [yf.Ticker(t) for t in tickers]
        return

    def _get_etf_price(self, ticker: yf.Ticker) -> float:
        """Helper function for fetching the latest price."""
        return ticker.fast_info.get("lastPrice")

    def _ready_for_update(self) -> float:
        """Function for limiting the update rate 
        such that we're not IP banned by Yahoo.
        Returns s remaining for next update"""
        time_diff = (datetime.now()-self._last_time).total_seconds()
        if time_diff > self._UPDATE_RATE:
            return time_diff
        else:
            return 0

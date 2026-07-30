import requests
import logging
from typing import Optional, List, Dict
import pandas as pd

from ..config import settings

logger = logging.getLogger(__name__)

class FREDConnector():
    def __init__(
            self,
            yield_codes: Optional[List] = None
        ):

        self._codes = yield_codes if yield_codes else settings.YIELD_CODES

    def get_yield_curves(self) -> pd.DataFrame:
        """
        Extracts the most recent yields for set codes.

        :param None:

        :return: Dataframe of yields. Dataframe is empty upon failure.
        """

        # Define URL and parameters for request
        url = "https://api.stlouisfed.org/fred/series/observations"
        params = [{
            "series_id": code,
            "api_key": settings.FRED_API_KEY.get_secret_value(),
            "file_type": "json",
            "limit": 1, # Only take the latest yield
            "sort_order": "desc"
        } for code in self._codes]

        # Return values
        ret = []

        # Make requests
        for p in params:
            # Try and get data
            try:
                response = requests.get(url, params=p)
                response.raise_for_status()
            except requests.exceptions.RequestException as e:
                logger.warning(f"""
                Yield request failed for params = {p}. 
                Function will return None
                Error: {e}""")
                return pd.DataFrame()

            # Extract usefull data
            data = response.json()
            y = data["observations"][0]["value"]
            date = data["observations"][0]["date"]

            # Format to form expected by DB
            ret.append({
                "symbol": p["series_id"],
                "time": date,
                "yield_percent": y,
            })

        # Convert to dataframe
        df = pd.DataFrame(ret)
        df["time"] = pd.to_datetime(df["time"]).dt.date

        return df

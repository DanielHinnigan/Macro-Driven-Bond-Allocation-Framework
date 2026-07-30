import requests
import logging
from typing import Optional, List, Dict

from ..config import settings

logger = logging.getLogger(__name__)

class FREDConnector():
    def __init__(
            self,
            yield_codes: Optional[List] = None
        ):

        self._codes = yield_codes if yield_codes else settings.YIELD_CODES

    def get_yield_curves(self) -> Dict:
        """
        Extracts the most recent yields for set codes.

        :param None:

        :return: List of yield curves if succesfull. Otherwise, None.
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
        ret = {}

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
                return None

            # Extract usefull data
            data = response.json()
            y = data["observations"][0]["value"]
            date = data["observations"][0]["date"]

            ret[p["series_id"]] = {
                "yield": y,
                "date": date
            }

        return ret

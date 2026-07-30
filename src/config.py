from pydantic_settings import BaseSettings

from typing import List, Dict

class Settings(BaseSettings):
    # Settings for data
    DATA_PROVIDER: str = "yfinance"

    # ETFs to trade
    ETF: List[str] = ["HYG", "TLT", "IEF"]

    # DB Config
    DB_CONFIG: Dict[str, str] = {
        "host": "localhost",
        "port": "5433", 
        "database": "postgres",
        "user": "postgres",
        "password": "mysecretpassword"
    }

# Create a single, global instance of the settings
# Should be imported when using this config file
settings = Settings()
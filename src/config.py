from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr

from typing import List, Dict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )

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

    # Maturities to watch
    YIELD_CODES: List[str] = ["DGS1MO", "DGS3MO", "DGS6MO", "DGS1", "DGS2",  "DGS3",
                            "DGS5", "DGS7", "DGS10", "DGS20", "DGS30"]
    # FRED API key
    FRED_API_KEY: SecretStr = SecretStr("")

# Create a single, global instance of the settings
# Should be imported when using this config file
settings = Settings()
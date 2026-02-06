from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
import os


class Settings(BaseSettings):
    frankfurter_base_url: str
    static_rates_file: Path

    model_config = SettingsConfigDict(env_file="configs/.env",  env_file_encoding='utf-8')

settings = Settings()

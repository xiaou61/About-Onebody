from functools import lru_cache
import os

from pydantic import BaseModel


class Settings(BaseModel):
    app_name: str = os.getenv("APP_NAME", "About Her API")
    environment: str = os.getenv("APP_ENV", "development")
    storage_root: str = os.getenv("STORAGE_ROOT", "storage")


@lru_cache
def get_settings() -> Settings:
    return Settings()

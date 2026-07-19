"""
MyHome — Configuration module.
Reads settings from environment variables or .env file.
"""

from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "MyHome"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./myhome.db"

    # MQTT
    MQTT_BROKER_HOST: str = "localhost"
    MQTT_BROKER_PORT: int = 1883
    MQTT_TOPIC_PREFIX: str = "myhome"

    # Devices are marked offline when silent for this long (seconds)
    DEVICE_OFFLINE_TIMEOUT: int = 30
    WATCHDOG_INTERVAL: int = 10

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Frontend
    STATIC_DIR: str = str(Path(__file__).parent.parent / "static")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()

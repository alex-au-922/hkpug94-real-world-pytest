from pydantic import Field, NonNegativeFloat, NonNegativeInt
from pydantic_settings import BaseSettings, SettingsConfigDict


class HTTPSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="HTTP_")
    max_retries: NonNegativeInt = 5
    default_timeout: NonNegativeFloat = 30


class NEOSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="NEO_")
    api_key: str


class NotificationSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="NOTIFICATION_")
    channel_name: str = "hkpug94-asteroid-defense-2026"


class Settings(BaseSettings):
    http: HTTPSettings = Field(default_factory=HTTPSettings)
    neo: NEOSettings = Field(default_factory=NEOSettings)  # type: ignore
    notification: NotificationSettings = Field(default_factory=NotificationSettings)

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./blitz_istanbul.db"
    app_env: str = "dev"
    monad_rpc_url: str | None = None
    monad_chain_id: int | None = None
    monad_payment_contract_address: str | None = None
    monad_registry_contract_address: str | None = None
    monad_backend_private_key: str | None = None
    monad_enforce_onchain_payment: bool = False
    monad_commit_enabled: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()

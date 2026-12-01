"""Settings read from environment variables (12-factor). `.env.example` documents each one."""

from functools import lru_cache
from typing import Literal

from cryptography.fernet import Fernet
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_JWT_SECRET = "dev-only-secret-change-me-0123456789abcdef"
# A real Fernet key, but public: it only exists so local runs and tests can encrypt (ADR-052).
DEV_CREDENTIALS_KEY = "ZGV2LW9ubHktc3dyLWNyZWRlbnRpYWxzLWtleS0wMDA="


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    environment: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"

    database_url: str = "postgresql+asyncpg://swr:swr@localhost:5432/swr"
    redis_url: str = "redis://localhost:6379/0"

    # Shared with Next.js: it signs the API token, FastAPI verifies it (ADR-017).
    api_jwt_secret: str = Field(default=DEV_JWT_SECRET, min_length=32)
    api_jwt_audience: str = "swr-api"
    api_jwt_issuer: str = "swr-web"

    cors_origins: str = "http://localhost:3000"

    # Fernet keys that encrypt stored platform credentials (ADR-052), comma separated. The FIRST
    # encrypts; all of them decrypt, so a rotation adds a new key at the front. Generate one with:
    #   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    credentials_keys: str = DEV_CREDENTIALS_KEY

    # First season loaded from nflverse for the model's history and backtests.
    nflverse_first_season: int = 2016  # ADR-062: training history from 2016

    # Where Sleeper's public API lives. Overridden only by end-to-end tests (a local stand-in
    # serving recorded responses), so tests never depend on the live service.
    sleeper_base_url: str = "https://api.sleeper.app/v1"
    # ESPN's public NFL scoreboard: game clocks for live win chance (ADR-044). Same override.
    espn_scoreboard_url: str = "https://site.api.espn.com/apis/site/v2/sports/football/nfl"
    # ESPN's per-team injury feed (late injuries, P4 step 10d, ADR-074); undocumented too.
    espn_core_url: str = "https://sports.core.api.espn.com/v2/sports/football/leagues/nfl"
    # ESPN's per-player news (Rotowire notes, P4 step 10f, ADR-069/083); undocumented too.
    espn_news_url: str = "https://site.api.espn.com/apis/fantasy/v2/games/ffl/news/players"

    # ESPN fantasy API (ADR-053). The base URLs are overridden only by end-to-end tests, which
    # serve recorded league responses from a local stand-in.
    espn_base_url: str = "https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl"
    espn_fan_url: str = "https://fan.api.espn.com/apis/v2/fans"

    # Background work switches. Both default on; end-to-end tests turn them off so the data they
    # seed is never replaced by a scheduled or first-run load from the internet.
    initial_ingest: bool = True  # the worker loads NFL history on first start
    cron_enabled: bool = True  # hourly syncs and the daily player/nflverse refresh

    # Manual refresh rate limit (per user, per league).
    refresh_min_interval_seconds: int = 60

    # Owner alerts (P4 step 10b, ADR-076/081): a failed model training is emailed through the
    # same service as sign-in links when both are set; otherwise it is only logged. Never commit.
    resend_api_key: str = ""
    owner_alert_email: str = ""
    email_from: str = "Sunday War Room <alerts@example.com>"

    # The app's owners (P4 step 10g, ADR-081): comma-separated sign-in emails, set locally and
    # never committed. Owners can preview an unshipped model; a database role may replace this
    # with an owner dashboard later (backlog).
    owner_emails: str = ""

    @property
    def owner_email_set(self) -> frozenset[str]:
        return frozenset(e.strip().lower() for e in self.owner_emails.split(",") if e.strip())

    @model_validator(mode="after")
    def _no_dev_secret_in_production(self) -> "Settings":
        if self.environment == "production" and self.api_jwt_secret == DEV_JWT_SECRET:
            raise ValueError("API_JWT_SECRET must be set to a real secret in production")
        keys = self.credentials_key_list
        if not keys:
            raise ValueError("CREDENTIALS_KEYS needs at least one Fernet key")
        for key in keys:
            try:
                Fernet(key)
            except ValueError as exc:
                raise ValueError("CREDENTIALS_KEYS holds an invalid Fernet key") from exc
        if self.environment == "production" and DEV_CREDENTIALS_KEY in keys:
            raise ValueError("CREDENTIALS_KEYS must not include the development key in production")
        return self

    @property
    def credentials_key_list(self) -> list[str]:
        return [k.strip() for k in self.credentials_keys.split(",") if k.strip()]

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

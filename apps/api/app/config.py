from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "RevenueOS AI API")
    environment: str = os.getenv("APP_ENV", "development")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./revenueos.db")
    jwt_secret: str = os.getenv("JWT_SECRET", "local-dev-only-change-me-change-this-32chars")
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = int(os.getenv("ACCESS_TOKEN_MINUTES", "60"))
    automation_key: str = os.getenv("REVENUEOS_AUTOMATION_KEY", "local-automation-key")
    smtp_host: str = os.getenv("SMTP_HOST", "mailpit")
    smtp_port: int = int(os.getenv("SMTP_PORT", "1025"))
    smtp_enabled: bool = os.getenv("SMTP_ENABLED", "false").lower() == "true"
    frontend_origin: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")
    demo_seed_on_start: bool = os.getenv("DEMO_SEED_ON_START", "true").lower() == "true"
    demo_mode: bool = os.getenv("APP_MODE", "demo").lower() == "demo"

    @property
    def local_demo(self) -> bool:
        return self.demo_mode and self.environment == "development"


settings = Settings()

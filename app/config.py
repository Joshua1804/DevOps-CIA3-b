import os


class Settings:
    """Environment-driven config (12-factor) so the same image runs everywhere."""

    def __init__(self) -> None:
        self.database_url = os.getenv("DATABASE_URL", "sqlite:///./bank.db")
        self.jwt_secret = os.getenv("JWT_SECRET", "dev-only-secret-change-me")
        self.jwt_ttl_seconds = int(os.getenv("JWT_TTL_SECONDS", "3600"))
        # Chaos knobs: let us demo alerts without breaking real code.
        self.chaos_error_rate = float(os.getenv("CHAOS_ERROR_RATE", "0"))
        self.chaos_latency_ms = int(os.getenv("CHAOS_LATENCY_MS", "0"))


settings = Settings()

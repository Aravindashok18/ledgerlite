import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # Postgres in production (see README); defaults to a local SQLite file
    # since this machine has no Postgres/Docker/admin rights to install one.
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./ledgerlite.db")
    env: str = os.getenv("ENV", "development")
    log_level: str = os.getenv("LOG_LEVEL", "info")
    max_upload_rows: int = int(os.getenv("MAX_UPLOAD_ROWS", "50000"))


settings = Settings()

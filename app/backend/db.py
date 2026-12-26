from pathlib import Path
from typing import Literal
from pydantic import SecretStr, Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL, create_engine, text
from sqlalchemy.orm import sessionmaker


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=Path(__file__).with_name(".env"), extra="ignore")
    db_host: str = "localhost"
    db_port: int = Field(4000, ge=1, le=65535)
    db_name: Literal["foodrescue_db"] = "foodrescue_db"
    db_user: str = "root"
    db_password: SecretStr = SecretStr("")
    jwt_secret: SecretStr = SecretStr("")
    cookie_secure: bool = False
    gemini_api_key: SecretStr = SecretStr("")
    gemini_model: str = "gemini-2.5-flash"


settings = Settings()
url = URL.create("mysql+pymysql", username=settings.db_user,
                 password=settings.db_password.get_secret_value(), host=settings.db_host,
                 port=settings.db_port, database=settings.db_name, query={
    "charset": "utf8mb4",
    "ssl_verify_cert": "true",
    "ssl_verify_identity": "true"
})
engine = create_engine(url, pool_pre_ping=True, isolation_level="READ COMMITTED", connect_args={"connect_timeout": 4})
Session = sessionmaker(engine, expire_on_commit=False)


def get_session():
    with Session.begin() as session:
        yield session


def check(connection):
    version, name = connection.execute(text("SELECT VERSION(), DATABASE()")).one()
    if not (
    "tidb" in version.lower()
    or (version.startswith("8.") and "mariadb" not in version.lower())
) or name != settings.db_name:
        raise RuntimeError("Expected MySQL 8.x and foodrescue_db")
    return version


if __name__ == "__main__":
    from sqlalchemy.exc import SQLAlchemyError
    try:
        with engine.connect() as connection:
            print("Connected to foodrescue_db on MySQL", check(connection))
    except SQLAlchemyError as exc:
        code = getattr(getattr(exc, "orig", None), "args", ["unknown"])[0]
        raise SystemExit(f"MySQL connection failed ({code}). Check service, backend/.env and database/init.sql.")

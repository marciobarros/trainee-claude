import os


def _normalized_database_url():
    url = os.environ.get("DATABASE_URL", "postgresql+psycopg2://postgres:root@localhost:5432/trainee")
    # O Render (assim como o Heroku) fornece a URL com o esquema "postgres://",
    # que o SQLAlchemy 1.4+ não reconhece mais.
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg2://", 1)
    return url


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
    SQLALCHEMY_DATABASE_URI = _normalized_database_url()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAX_CONTENT_LENGTH = 1 * 1024 * 1024

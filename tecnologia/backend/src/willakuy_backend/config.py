import os
from dataclasses import dataclass, field

from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


@dataclass(frozen=True)
class Settings:
    database_url: str = field(repr=False)
    rag_factory: str | None = None
    cors_origins: tuple[str, ...] = ()

    @classmethod
    def from_env(cls) -> "Settings":
        raw_url = os.environ.get("DATABASE_URL", "")
        try:
            url = make_url(raw_url)
            valid = url.drivername == "postgresql+psycopg" and bool(url.database)
        except ArgumentError:
            valid = False
        if not valid:
            raise RuntimeError(
                "Configure DATABASE_URL con una URL PostgreSQL (postgresql+psycopg)."
            ) from None
        origins = tuple(
            item.strip()
            for item in os.environ.get("WILLAKUY_CORS_ORIGINS", "").split(",")
            if item.strip()
        )
        if "*" in origins:
            raise RuntimeError("Configure origenes CORS explicitos, sin comodines.")
        return cls(raw_url, os.environ.get("WILLAKUY_RAG_FACTORY") or None, origins)

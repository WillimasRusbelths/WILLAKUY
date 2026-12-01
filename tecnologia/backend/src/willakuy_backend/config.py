import os
import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


@dataclass(frozen=True)
class Settings:
    database_url: str = field(repr=False)
    rag_factory: str | None = None
    cors_origins: tuple[str, ...] = ()
    llm_enabled: bool = False
    rag_corpus: str = "piloto"
    admin_google_cliente: str | None = None
    admin_origen: str | None = None

    def __post_init__(self):
        if self.admin_google_cliente is None and self.admin_origen is None:
            return
        origen = urlsplit(self.admin_origen or "")
        if (
            not self.admin_google_cliente
            or not re.fullmatch(
                r"[a-zA-Z0-9-]+\.apps\.googleusercontent\.com", self.admin_google_cliente
            )
            or origen.scheme != "https"
            or not origen.hostname
            or origen.username is not None
            or origen.path
            or origen.query
            or origen.fragment
            or self.admin_origen != f"https://{origen.netloc}"
        ):
            raise ValueError("Configure el ID de cliente Google y el origen HTTPS administrativo.")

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
        corpus = os.environ.get("RAG_CORPUS", "piloto")
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", corpus):
            raise RuntimeError("RAG_CORPUS inválido.")
        return cls(
            raw_url,
            os.environ.get("WILLAKUY_RAG_FACTORY") or None,
            origins,
            os.environ.get("WILLAKUY_LLM_ENABLED", "false") == "true",
            corpus,
            os.environ.get("WILLAKUY_ADMIN_GOOGLE_CLIENT_ID") or None,
            os.environ.get("WILLAKUY_ADMIN_ORIGIN") or None,
        )


@dataclass(frozen=True)
class AsistenteSqlSettings:
    """Controles internos del operador; Settings HTTP no los lee."""

    habilitado: bool = False
    statement_timeout_ms: int = 3000

    def __post_init__(self) -> None:
        if type(self.habilitado) is not bool:
            raise ValueError("ASISTENTE_SQL_HABILITADO debe ser true o false.")
        if (
            type(self.statement_timeout_ms) is not int
            or not 100 <= self.statement_timeout_ms <= 10000
        ):
            raise ValueError("ASISTENTE_SQL_STATEMENT_TIMEOUT_MS debe estar entre 100 y 10000.")

    @classmethod
    def from_env(cls) -> "AsistenteSqlSettings":
        habilitado = os.environ.get("ASISTENTE_SQL_HABILITADO", "false")
        timeout = os.environ.get("ASISTENTE_SQL_STATEMENT_TIMEOUT_MS", "3000")
        if habilitado not in {"true", "false"}:
            raise ValueError("ASISTENTE_SQL_HABILITADO debe ser true o false.")
        if not re.fullmatch(r"[0-9]{1,5}", timeout):
            raise ValueError("ASISTENTE_SQL_STATEMENT_TIMEOUT_MS debe estar entre 100 y 10000.")
        return cls(habilitado == "true", int(timeout))

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from psycopg.conninfo import conninfo_to_dict


@dataclass(frozen=True)
class Settings:
    database_url: str = field(repr=False)
    model_manifest: Path
    corpus: str = "piloto"
    chunk_tokens: int = 256
    overlap_tokens: int = 32
    cpu_threads: int = 2

    def __post_init__(self):
        url = self.database_url.replace("postgresql+psycopg://", "postgresql://", 1)
        try:
            if not url.startswith(("postgresql://", "postgres://")):
                raise ValueError
            conninfo_to_dict(url)
        except Exception:
            raise ValueError("DATABASE_URL debe identificar PostgreSQL.") from None
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", self.corpus):
            raise ValueError("RAG_CORPUS inválido.")
        if not 16 <= self.chunk_tokens <= 480 or not 0 <= self.overlap_tokens < self.chunk_tokens:
            raise ValueError("Tamaño o solapamiento de fragmentos inválido.")
        if not 1 <= self.cpu_threads <= 16:
            raise ValueError("RAG_CPU_THREADS debe estar entre 1 y 16.")
        object.__setattr__(self, "database_url", url)
        object.__setattr__(self, "model_manifest", Path(self.model_manifest))

    @classmethod
    def from_env(cls):
        try:
            return cls(
                database_url=os.environ["DATABASE_URL"],
                model_manifest=Path(os.environ["RAG_MODEL_MANIFEST"]),
                corpus=os.environ.get("RAG_CORPUS", "piloto"),
                chunk_tokens=int(os.environ.get("RAG_CHUNK_TOKENS", "256")),
                overlap_tokens=int(os.environ.get("RAG_OVERLAP_TOKENS", "32")),
                cpu_threads=int(os.environ.get("RAG_CPU_THREADS", "2")),
            )
        except (KeyError, ValueError):
            raise ValueError("Configure DATABASE_URL y los parámetros RAG válidos.") from None

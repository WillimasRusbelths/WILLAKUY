"""Comprobaciones de compatibilidad para el ensayo de restauración de S6."""

from pathlib import Path

from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection

_ALEMBIC = Path(__file__).resolve().parents[1] / "alembic.ini"
_TABLAS = {"plaza", "rag_corpus", "rag_documento", "rag_fragmento"}


def verificar_esquema_restaurado(
    conexion: Connection, *, pgvector_esperado: str
) -> dict[str, str | list[str]]:
    """Compara el destino con las migraciones del checkout y pgvector del origen."""
    esperadas = set(ScriptDirectory.from_config(Config(str(_ALEMBIC))).get_heads())
    revisiones = set(MigrationContext.configure(conexion).get_current_heads())
    if revisiones != esperadas:
        raise ValueError("La revisión de Alembic del destino es incompatible.")

    faltantes = _TABLAS - set(inspect(conexion).get_table_names())
    if faltantes:
        raise ValueError(f"Faltan tablas requeridas en el destino: {', '.join(sorted(faltantes))}.")

    version = conexion.scalar(text("SELECT extversion FROM pg_extension WHERE extname = 'vector'"))
    if not version or version != pgvector_esperado:
        raise ValueError("La versión instalada de pgvector es incompatible con el origen.")

    return {"alembic": sorted(revisiones), "pgvector": version}

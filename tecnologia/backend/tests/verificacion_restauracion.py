"""Comprobaciones de esquema y API para el ensayo de restauración de S6."""

from datetime import date
from pathlib import Path

from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Connection, make_url
from willakuy_backend import plazas
from willakuy_backend.api import create_app
from willakuy_backend.config import Settings

_ALEMBIC = Path(__file__).resolve().parents[1] / "alembic.ini"
_TABLAS = {
    "plaza",
    "rag_corpus",
    "rag_documento",
    "rag_fragmento",
    "documento_sql_version",
    "documento_sql_pagina",
    "catalogo_publicacion",
    "catalogo_relacion",
    "instalacion",
    "seguimiento",
    "aviso_evento",
    "aviso",
    "admin_acceso",
    "admin_desafio",
    "admin_sesion",
    "admin_historial",
}
_PGVECTOR = text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")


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

    version = conexion.scalar(_PGVECTOR)
    if not version or version != pgvector_esperado:
        raise ValueError("La versión instalada de pgvector es incompatible con el origen.")

    return {"alembic": sorted(revisiones), "pgvector": version}


def consultar_plaza(url: str, *, plaza_id: str, hoy: date) -> dict:
    """Consulta el contrato HTTP de plazas con FastAPI y PostgreSQL reales."""
    app = create_app(Settings(url))
    app.dependency_overrides[plazas.hoy_lima] = lambda: hoy
    with TestClient(app) as cliente:
        salud = cliente.get("/api/v1/salud")
        if salud.status_code != 200 or salud.json() != {"estado": "disponible"}:
            raise ValueError(f"La API de prueba no está disponible (HTTP {salud.status_code}).")
        detalle = cliente.get(f"/api/v1/plazas/{plaza_id}")
        if detalle.status_code != 200:
            raise ValueError(
                f"El detalle de la plaza no respondió HTTP 200 ({detalle.status_code})."
            )
        return {
            "salud_http": salud.status_code,
            "detalle_http": detalle.status_code,
            "plaza": detalle.json(),
        }


def comparar_plaza_restaurada(
    origen: str, destino: str, *, plaza_esperada: dict, hoy: date
) -> dict:
    """Comprueba compatibilidad y compara ambos resultados HTTP con la fixture."""
    urls = (make_url(origen), make_url(destino))
    identidades = {(url.host, url.port or 5432, url.database) for url in urls}
    if len(identidades) != 2:
        raise ValueError("El origen y el destino deben ser bases distintas.")

    engine_origen = create_engine(origen)
    engine_destino = create_engine(destino)
    try:
        with engine_origen.connect() as conn:
            pgvector = conn.scalar(_PGVECTOR)
            if not pgvector:
                raise ValueError("El origen carece de pgvector.")
            esquema_origen = verificar_esquema_restaurado(conn, pgvector_esperado=pgvector)
        with engine_destino.connect() as conn:
            esquema_destino = verificar_esquema_restaurado(conn, pgvector_esperado=pgvector)
    finally:
        engine_destino.dispose()
        engine_origen.dispose()

    plaza_id = plaza_esperada["id"]
    antes = consultar_plaza(origen, plaza_id=plaza_id, hoy=hoy)
    despues = consultar_plaza(destino, plaza_id=plaza_id, hoy=hoy)
    for nombre, respuesta in (("origen", antes), ("destino", despues)):
        if respuesta["plaza"] != plaza_esperada:
            raise ValueError(f"El detalle HTTP del {nombre} difiere de la plaza esperada.")
    return {
        "estado": "verificado",
        "origen": {"esquema": esquema_origen, **antes},
        "destino": {"esquema": esquema_destino, **despues},
        "campos_verificados": sorted(plaza_esperada),
    }

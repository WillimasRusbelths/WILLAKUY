"""Recursos aislados de comprobación; no se importa desde la aplicación."""

import os
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[2]
_OWNED_DATABASES = set()


@contextmanager
def temporary_databases(*labels):
    raw = os.environ.get("WILLAKUY_TEST_ADMIN_URL", "")
    if not raw:
        raise ValueError("Configure WILLAKUY_TEST_ADMIN_URL para un PostgreSQL local de pruebas.")
    admin = make_url(raw)
    if admin.drivername != "postgresql+psycopg":
        raise ValueError("Se requiere postgresql+psycopg para las comprobaciones.")
    dsn = admin.set(drivername="postgresql").render_as_string(hide_password=False)
    created = []
    urls = {}
    with psycopg.connect(dsn, autocommit=True, connect_timeout=5) as connection:
        version = int(connection.execute("SHOW server_version_num").fetchone()[0])
        if not 160000 <= version < 170000:
            raise ValueError("La aceptación requiere PostgreSQL 16.")
        try:
            for label in labels:
                name = "willakuy_" + uuid4().hex[:16] + "_test"
                connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
                created.append(name)
                _OWNED_DATABASES.add(name)
                urls[label] = admin.set(database=name).render_as_string(hide_password=False)
            yield urls
        finally:
            for name in reversed(created):
                # Solo nombres aleatorios creados por esta invocación, sin FORCE ni otras DB.
                connection.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
                _OWNED_DATABASES.discard(name)


@contextmanager
def database_unavailable(url):
    """Caída real y reversible de una DB creada por esta misma comprobación."""
    name = make_url(url).database
    if name not in _OWNED_DATABASES:
        raise ValueError("Solo se puede interrumpir la base temporal propia.")
    admin = make_url(os.environ["WILLAKUY_TEST_ADMIN_URL"]).set(drivername="postgresql")
    with psycopg.connect(
        admin.render_as_string(hide_password=False), autocommit=True
    ) as connection:
        connection.execute(
            sql.SQL("ALTER DATABASE {} ALLOW_CONNECTIONS false").format(sql.Identifier(name))
        )
        try:
            connection.execute(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                "WHERE datname=%s AND pid<>pg_backend_pid()",
                (name,),
            )
            yield
        finally:
            connection.execute(
                sql.SQL("ALTER DATABASE {} ALLOW_CONNECTIONS true").format(sql.Identifier(name))
            )

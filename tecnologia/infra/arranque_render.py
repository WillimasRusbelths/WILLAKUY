"""Arranque del piloto: migraciones serializadas y API con PORT."""

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool

ROOT = Path(__file__).resolve().parents[2]
LOCK_ID = 57494004


def main():
    os.chdir(ROOT)
    port = os.environ.get("PORT", "8000")
    if not port.isascii() or not port.isdecimal() or not 1 <= int(port) <= 65535:
        print("PORT debe ser un entero entre 1 y 65535.", file=sys.stderr)
        return 1

    factory = "willakuy_rag.recuperacion_sql:crear_retriever"
    if os.environ.get("WILLAKUY_RAG_FACTORY") != factory:
        print("Configure la fabrica SQL del piloto.", file=sys.stderr)
        return 1
    if importlib.util.find_spec("willakuy_rag.recuperacion_sql") is None:
        print("Falta integrar el perfil SQL de la tarea 1.5.", file=sys.stderr)
        return 1

    engine = None
    try:
        url = make_url(os.environ.get("DATABASE_URL", ""))
        if url.drivername != "postgresql+psycopg" or not url.database:
            raise ValueError("Configuracion de base invalida")
        engine = create_engine(url, poolclass=NullPool, connect_args={"connect_timeout": 10})
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            acquired = conn.execute(
                text("SELECT pg_try_advisory_lock(:key)"), {"key": LOCK_ID}
            ).scalar_one()
            if not acquired:
                print("Otra migracion esta en curso. Reintente el arranque.", file=sys.stderr)
                return 1
            try:
                result = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "alembic",
                        "-c",
                        "tecnologia/backend/alembic.ini",
                        "upgrade",
                        "head",
                    ],
                    capture_output=True,
                    timeout=600,
                    check=False,
                )
                if result.returncode != 0:
                    print("Fallo la migracion. API no iniciada.", file=sys.stderr)
                    return 1
            finally:
                conn.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": LOCK_ID})
    except Exception:
        print("Fallo la preparacion de la base. API no iniciada.", file=sys.stderr)
        return 1
    finally:
        if engine is not None:
            engine.dispose()

    print("Migraciones completadas. Iniciando API.", flush=True)
    os.execv(
        sys.executable,
        [
            sys.executable,
            "-m",
            "uvicorn",
            (
                "willakuy_backend.piloto_nube:create_app"
                if os.environ.get("WILLAKUY_LLM_ENABLED", "false") == "true"
                else "willakuy_backend.api:create_app"
            ),
            "--factory",
            "--host",
            "0.0.0.0",
            "--port",
            str(int(port)),
            "--no-access-log",
        ],
    )


if __name__ == "__main__":
    sys.exit(main())

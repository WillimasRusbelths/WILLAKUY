"""Comprobación aislada de W1/W2 para documentar el candidato."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy.engine import make_url

from tecnologia.infra.acceptance import esperar_documental, run, server
from tecnologia.infra.acceptance_corpus_flutter import API, BUILD, WEB
from tecnologia.infra.acceptance_restauracion_flutter import main as comprobar_flutter
from tecnologia.infra.testing import temporary_databases
from tecnologia.rag.tests.evaluar_corpus_s5 import AUXILIAR, PRINCIPAL, cargar_casos, ingerir


def main():
    salida = Path(".artifacts/s6")
    salida.mkdir(parents=True, exist_ok=True)
    entorno = os.environ | {
        "RAG_CORPUS": PRINCIPAL,
        "WILLAKUY_RAG_FACTORY": "willakuy_rag.retrieval:crear_retriever",
        "WILLAKUY_CORS_ORIGINS": WEB,
    }
    _, inventarios, _ = cargar_casos()
    with temporary_databases("origen", "destino") as urls:
        entorno["DATABASE_URL"] = urls["origen"]
        run(
            [
                sys.executable,
                "-m",
                "alembic",
                "-c",
                "tecnologia/backend/alembic.ini",
                "upgrade",
                "head",
            ],
            entorno,
        )
        run(
            [
                sys.executable,
                "-m",
                "willakuy_backend.importador",
                "tecnologia/rag/tests/fixtures/plazas-sinteticas.csv",
            ],
            entorno,
            expected=1,
        )
        for nombre, corpus in (
            ("auxiliar", AUXILIAR),
            ("base", PRINCIPAL),
            ("revision", PRINCIPAL),
        ):
            assert not ingerir(inventarios[nombre], corpus, entorno)["pendientes"]

        contenedor = os.environ["WILLAKUY_S6_PG_CONTAINER"]
        pg = ["docker", "exec", "-i", contenedor]
        origen = make_url(urls["origen"]).database
        destino = make_url(urls["destino"]).database
        respaldo = subprocess.check_output(
            [*pg, "pg_dump", "-U", "postgres", "--format=custom", origen]
        )
        subprocess.run(
            [
                *pg,
                "pg_restore",
                "-U",
                "postgres",
                "-d",
                destino,
                "--no-owner",
                "--no-privileges",
                "--single-transaction",
                "--exit-on-error",
            ],
            input=respaldo,
            check=True,
        )
        (salida / "respaldo-verificado.json").write_text(
            json.dumps({"sha256": hashlib.sha256(respaldo).hexdigest(), "restaurado": True}),
            encoding="utf-8",
        )

        entorno["DATABASE_URL"] = urls["destino"]
        api = [
            sys.executable,
            "-m",
            "uvicorn",
            "tecnologia.infra.tests.live_api:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
        ]
        web = [
            sys.executable,
            "-m",
            "http.server",
            "8080",
            "--bind",
            "127.0.0.1",
            "--directory",
            str(BUILD),
        ]
        with (
            server(api, entorno, API + "/api/v1/salud", salida / "api.log") as proceso,
            server(web, entorno, WEB, salida / "flutter.log"),
        ):
            esperar_documental(proceso, API, 120)
            comprobar_flutter(["--output", str(salida / "flutter")])


if __name__ == "__main__":
    main()

import os
import shutil
import subprocess
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest
from fastapi.testclient import TestClient
from willakuy_backend.api import create_app
from willakuy_backend.config import Settings

from tecnologia.infra.publicar_ensayo_avisos import DOCUMENTO, FIXTURES
from tecnologia.infra.testing import ROOT, temporary_databases

CORPUS = "ensayo_avisos_prueba"


@pytest.fixture
def origen_local(tmp_path):
    shutil.copytree(FIXTURES, tmp_path / "fixtures/ensayo-avisos")
    handler = partial(SimpleHTTPRequestHandler, directory=tmp_path)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as servidor:
        hilo = Thread(target=servidor.serve_forever, daemon=True)
        hilo.start()
        try:
            yield f"http://127.0.0.1:{servidor.server_port}", tmp_path
        finally:
            servidor.shutdown()
            hilo.join(timeout=3)


@pytest.mark.postgres
def test_aviso_publicado_una_vez_y_ficha_estable(origen_local):
    origen, archivos = origen_local
    with temporary_databases("ensayo_avisos") as urls:
        db = urls["ensayo_avisos"]
        env = os.environ | {"DATABASE_URL": db, "PYTHONIOENCODING": "utf-8"}
        subprocess.run(
            [
                sys.executable,
                "-m",
                "alembic",
                "-c",
                "tecnologia/backend/alembic.ini",
                "upgrade",
                "head",
            ],
            cwd=ROOT,
            env=env,
            check=True,
        )

        def correr(fase):
            return subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "tecnologia.infra.publicar_ensayo_avisos",
                    fase,
                    "--corpus",
                    CORPUS,
                    "--origen-fixtures",
                    origen,
                ],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=20,
            )

        antes_base = correr("actualizacion")
        assert antes_base.returncode == 1 and "Primero publique" in antes_base.stderr
        base = correr("base")
        assert base.returncode == 0, base.stderr
        sin_seguidor = correr("actualizacion")
        assert sin_seguidor.returncode == 1 and "seguimiento de prueba" in sin_seguidor.stderr

        with TestClient(create_app(Settings(db, rag_corpus=CORPUS))) as cliente:
            credencial = cliente.post("/api/v1/instalaciones", json={"transporte": "cabecera"})
            assert credencial.status_code == 201
            headers = {"Authorization": f"Bearer {credencial.json()['credencial']}"}
            for alcance in ("documento", "convocatoria"):
                respuesta = cliente.put(
                    f"/api/v1/seguimientos/{alcance}/{DOCUMENTO}", headers=headers
                )
                assert respuesta.status_code == 201
            assert cliente.get("/api/v1/avisos", headers=headers).json()["items"] == []

            ruta = archivos / "fixtures/ensayo-avisos/actualizacion.pdf"
            original = ruta.read_bytes()
            ruta.write_bytes(b"PDF distinto")
            incorrecta = correr("actualizacion")
            assert incorrecta.returncode == 1 and "no coincide" in incorrecta.stderr
            ruta.write_bytes(original)
            for _ in range(2):
                actualizacion = correr("actualizacion")
                assert actualizacion.returncode == 0, actualizacion.stderr
            assert correr("base").returncode == 1

            avisos = cliente.get("/api/v1/avisos", headers=headers).json()["items"]
            assert len(avisos) == 1
            aviso = avisos[0]
            assert aviso["publicacion"]["id"] == DOCUMENTO
            assert aviso["publicacion"]["fuente_url"] == origen + (
                "/fixtures/ensayo-avisos/actualizacion.pdf"
            )
            ficha = cliente.get(f"/api/v1/publicaciones/{DOCUMENTO}").json()
            assert ficha["version"] == aviso["publicacion"]["version"]

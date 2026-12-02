import asyncio
import os
import subprocess
import sys
from datetime import date

import httpx
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from willakuy_backend import catalogo_publicaciones
from willakuy_rag.recuperacion_sql import RecuperadorSql

from tecnologia.infra import cargar_pn12
from tecnologia.infra.cargar_pn12 import cargar, preparar
from tecnologia.infra.testing import temporary_databases


@pytest.mark.postgres
def test_carga_pn12_real_y_reintento(monkeypatch):
    cliente_real = httpx.Client

    def respuesta(request):
        archivo = request.url.path.rsplit("/", 1)[-1]
        return httpx.Response(200, content=(cargar_pn12.PDFS / archivo).read_bytes())

    def cliente_controlado(**kwargs):
        return cliente_real(transport=httpx.MockTransport(respuesta), **kwargs)

    monkeypatch.setattr(cargar_pn12.httpx, "Client", cliente_controlado)
    lote = preparar()
    with temporary_databases("carga_pn12") as urls:
        url = urls["carga_pn12"]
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
            env=os.environ | {"DATABASE_URL": url},
            check=True,
        )
        primera = asyncio.run(cargar(url, "piloto", lote))
        repetida = asyncio.run(cargar(url, "piloto", lote))
        assert len(primera) == 4 and all(not doc["reutilizada"] for doc in primera)
        assert len(repetida) == 4 and all(doc["reutilizada"] for doc in repetida)
        engine = create_engine(url)
        try:
            with engine.connect() as conn:
                assert (
                    conn.scalar(text("SELECT count(*) FROM documento_sql_version WHERE activo"))
                    == 4
                )
                assert (
                    conn.scalar(text("SELECT count(*) FROM documento_sql_pagina WHERE revisada"))
                    == 7
                )
                assert (
                    conn.scalar(text("SELECT count(*) FROM catalogo_publicacion WHERE publica"))
                    == 4
                )
                assert conn.scalar(text("SELECT count(*) FROM catalogo_relacion")) == 1
                eventos = conn.scalar(text("SELECT count(*) FROM aviso_evento"))
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "UPDATE catalogo_publicacion SET fecha_publicacion = :fecha WHERE id = :id"
                    ),
                    {"fecha": date(2026, 1, 1), "id": "pn12-cronograma"},
                )
            with pytest.raises(ValueError, match="ficha existente"):
                asyncio.run(cargar(url, "piloto", lote))
            with engine.connect() as conn:
                assert conn.scalar(text("SELECT count(*) FROM aviso_evento")) == eventos
                assert conn.scalar(
                    text(
                        "SELECT fecha_publicacion FROM catalogo_publicacion "
                        "WHERE id='pn12-cronograma'"
                    )
                ) == date(2026, 1, 1)
            rag = RecuperadorSql(url, "piloto")
            for consulta, esperado in (
                ("DEMO-2027-014", "pn12-resolucion"),
                ("DEMO-2027-002", "pn12-fe-erratas"),
            ):
                filas = asyncio.run(rag.buscar(consulta))
                assert any(
                    row["documento_id"] == esperado
                    and row["fuente_url"].startswith("https://willakuy-web.onrender.com/")
                    for row in filas
                )
            with Session(engine) as session:
                assert catalogo_publicaciones.listar(session, "piloto")["total"] == 4
                ficha = catalogo_publicaciones.detalle(session, "piloto", "pn12-cronograma")
                assert ficha["relacionadas"][0]["id"] == "pn12-fe-erratas"
        finally:
            engine.dispose()

"""Aceptacion de la herramienta con PostgreSQL 16/pgvector real, sin LLM."""

import asyncio
import os
import subprocess
import sys
from datetime import date
from pathlib import Path
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.orm import Session
from willakuy_backend import plazas
from willakuy_backend.api import create_app
from willakuy_backend.asistente_sql import HerramientaSqlAsistente
from willakuy_backend.config import AsistenteSqlSettings, Settings
from willakuy_backend.db import PlazaRegistro
from willakuy_backend.importador import importar_csv

from tecnologia.infra.testing import database_unavailable, temporary_databases

pytestmark = pytest.mark.postgres
ROOT = Path(__file__).resolve().parents[3]


def ejecutar(herramienta, solicitud):
    return asyncio.run(herramienta.ejecutar(solicitud))


@pytest.fixture(scope="module")
def db_url():
    # Helper de S1 exige version 16 y solo elimina sus DB temporales propias.
    with temporary_databases("asistente_sql") as urls:
        url = urls["asistente_sql"]
        entorno = os.environ | {"DATABASE_URL": url}
        migracion = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=ROOT / "tecnologia/backend",
            env=entorno,
            capture_output=True,
        )
        assert migracion.returncode == 0, "Fallo la migracion de la DB temporal"
        yield url


@pytest.fixture
def db(db_url, monkeypatch):
    engine = create_engine(db_url, pool_size=2, max_overflow=0, connect_args={"connect_timeout": 2})
    try:
        with engine.begin() as conn:
            assert conn.scalar(text("SHOW server_version_num")).startswith("16")
            assert conn.scalar(text("SELECT extversion FROM pg_extension WHERE extname='vector'"))
            conn.execute(text("TRUNCATE TABLE plaza"))
        with Session(engine) as session:
            reporte = importar_csv(
                session, ROOT / "tecnologia/rag/tests/fixtures/plazas-sinteticas.csv"
            )
        assert reporte["aceptadas"] == 4 and reporte["rechazadas"] == 1
        monkeypatch.setattr(plazas, "hoy_lima", lambda: date(2030, 1, 15))
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def herramienta(db):
    return HerramientaSqlAsistente(db, AsistenteSqlSettings(True))


def test_tres_operaciones_desde_python(herramienta, db):
    catalogos = ejecutar(herramienta, {"operacion": "catalogos"})
    assert catalogos.ok and catalogos.datos.ugels == ["UGEL-DEMO-A", "UGEL-DEMO-B"]
    listado = ejecutar(herramienta, {"operacion": "listar"})
    assert listado.ok and listado.origen == "SQL"
    assert listado.datos.total == 2
    assert [p.id for p in listado.datos.plazas] == ["demo-001", "demo-002"]
    detalle = ejecutar(herramienta, {"operacion": "detalle", "id": "demo-001"})
    assert detalle.ok and detalle.datos.id == listado.datos.plazas[0].id
    assert "publica" not in detalle.datos.model_dump()
    with Session(db) as session:
        assert detalle.datos.fuente_url == session.get(PlazaRegistro, "demo-001").fuente_url


@pytest.mark.parametrize(
    "ugel,total", [("UGEL-DEMO-A", 1), ("no-existe", 0), ("", 0), ("' OR 1=1 --", 0)]
)
def test_filtros_literales(herramienta, ugel, total):
    resultado = ejecutar(herramienta, {"operacion": "listar", "ugel": ugel})
    assert resultado.ok and resultado.datos.total == total


def test_catalogo_no_revela_ugel_privada(herramienta, db):
    with Session(db) as session, session.begin():
        session.get(PlazaRegistro, "demo-privada").ugel = "PRIVADA-SINTETICA"
    assert "PRIVADA-SINTETICA" not in ejecutar(herramienta, {"operacion": "catalogos"}).datos.ugels


def test_detalle_privado_igual_a_inexistente(herramienta):
    privado = ejecutar(herramienta, {"operacion": "detalle", "id": "demo-privada"})
    ausente = ejecutar(herramienta, {"operacion": "detalle", "id": "no-existe"})
    assert privado.error == ausente.error
    assert privado.error.codigo == "NO_ENCONTRADO"
    assert privado.id_solicitud != ausente.id_solicitud


def test_vigencia_y_estados_historicos(herramienta, db):
    with Session(db) as session, session.begin():
        a = session.get(PlazaRegistro, "demo-001")
        a.fecha_publicacion = date(2030, 1, 1)
        a.fecha_cierre = date(2030, 1, 15)
        b = session.get(PlazaRegistro, "demo-002")
        b.fecha_publicacion = date(2030, 1, 1)
        b.fecha_cierre = date(2030, 1, 14)
        session.get(PlazaRegistro, "demo-vencida").estado = "CERRADA"
    listado = ejecutar(herramienta, {"operacion": "listar"})
    assert [p.id for p in listado.datos.plazas] == ["demo-001"]
    assert (
        ejecutar(herramienta, {"operacion": "detalle", "id": "demo-002"}).datos.estado == "VENCIDA"
    )
    assert (
        ejecutar(herramienta, {"operacion": "detalle", "id": "demo-vencida"}).datos.estado
        == "CERRADA"
    )
    with Session(db) as session:
        assert session.get(PlazaRegistro, "demo-002").estado == "VIGENTE"


def test_paginacion_y_orden(herramienta, db):
    with Session(db) as session, session.begin():
        for i in range(23):
            session.add(
                PlazaRegistro(
                    id=f"p-{i:02}",
                    codigo=f"P-{i:02}",
                    institucion="SINTETICA",
                    ugel="PAGINADA",
                    cargo="DEMO",
                    fecha_publicacion=date(2030, 1, 13 if i < 2 else 14),
                    fecha_cierre=date(2030, 2, 1),
                    estado="VIGENTE",
                    fuente_url="https://example.org/fixture",
                    publica=True,
                )
            )
    datos = []
    for pagina, cantidad in [(1, 20), (2, 3), (1000, 0)]:
        resultado = ejecutar(
            herramienta, {"operacion": "listar", "ugel": "PAGINADA", "pagina": pagina}
        )
        assert resultado.ok and resultado.datos.total == 23
        assert resultado.datos.pagina == pagina and resultado.datos.tamano == 20
        assert len(resultado.datos.plazas) == cantidad
        datos.extend(resultado.datos.plazas)
    assert [p.id for p in datos] == [f"p-{i:02}" for i in range(2, 23)] + ["p-00", "p-01"]


def test_readonly_real_y_restauracion_pool(herramienta, db, monkeypatch):
    capturas = []
    consulta_real = plazas.catalogos

    def inspeccionar(session):
        capturas.append(
            (
                session.scalar(text("SHOW transaction_read_only")),
                session.scalar(text("SHOW statement_timeout")),
            )
        )
        return consulta_real(session)

    with monkeypatch.context() as m:
        m.setattr(plazas, "catalogos", inspeccionar)
        assert ejecutar(herramienta, {"operacion": "catalogos"}).ok
    assert capturas == [("on", "3s")]
    with db.begin() as conn:
        assert conn.scalar(text("SHOW transaction_read_only")) == "off"
        assert conn.scalar(text("SHOW statement_timeout")) == "0"


def test_escritura_bloqueada_y_rollback(herramienta, db, monkeypatch):
    def escribir(session):
        session.execute(text("UPDATE plaza SET cargo='NO_DEBE_GUARDARSE'"))

    with monkeypatch.context() as m:
        m.setattr(plazas, "catalogos", escribir)
        resultado = ejecutar(herramienta, {"operacion": "catalogos"})
    assert resultado.error.codigo == "SERVICIO_NO_DISPONIBLE"
    with Session(db) as session:
        assert session.scalar(select(func.count()).select_from(PlazaRegistro)) == 4
        assert (
            session.scalar(
                select(func.count())
                .select_from(PlazaRegistro)
                .where(PlazaRegistro.cargo == "NO_DEBE_GUARDARSE")
            )
            == 0
        )
    assert ejecutar(herramienta, {"operacion": "catalogos"}).ok


def test_timeout_real_recupera_pool(db, monkeypatch):
    herramienta = HerramientaSqlAsistente(db, AsistenteSqlSettings(True, 100))

    def esperar(session):
        session.execute(text("SELECT pg_sleep(0.3)"))

    with monkeypatch.context() as m:
        m.setattr(plazas, "catalogos", esperar)
        resultado = ejecutar(herramienta, {"operacion": "catalogos"})
    assert not resultado.ok and resultado.error.codigo == "TIEMPO_AGOTADO"
    assert "datos" not in resultado.model_dump()
    assert ejecutar(herramienta, {"operacion": "catalogos"}).ok


def test_db_caida_y_resultado_vacio_distintos(herramienta, db_url):
    vacio = ejecutar(herramienta, {"operacion": "listar", "ugel": "no-existe"})
    assert vacio.ok and vacio.datos.total == 0
    with database_unavailable(db_url):
        fallo = ejecutar(herramienta, {"operacion": "listar", "ugel": "no-existe"})
    assert not fallo.ok and fallo.error.codigo == "SERVICIO_NO_DISPONIBLE"
    assert vacio.id_solicitud != fallo.id_solicitud
    assert ejecutar(herramienta, {"operacion": "catalogos"}).ok


def test_error_inesperado_sin_fuga(herramienta, monkeypatch, caplog):
    def fallar(_session):
        raise RuntimeError("secreto-SINTETICO-del-test")

    monkeypatch.setattr(plazas, "catalogos", fallar)
    resultado = ejecutar(herramienta, {"operacion": "catalogos"})
    assert resultado.error.codigo == "ERROR_INTERNO"
    assert "secreto-SINTETICO-del-test" not in resultado.model_dump_json() + caplog.text


def test_concurrencia_sesiones_independientes(db, monkeypatch):
    barrera = Barrier(2, timeout=5)
    observadas = []

    def observar(session):
        pid = session.scalar(text("SELECT pg_backend_pid()"))
        timeout = session.scalar(text("SHOW statement_timeout"))
        barrera.wait()
        observadas.append((pid, timeout, id(session)))
        return plazas.Catalogos(ugels=[])

    monkeypatch.setattr(plazas, "catalogos", observar)
    a = HerramientaSqlAsistente(db, AsistenteSqlSettings(True, 500))
    b = HerramientaSqlAsistente(db, AsistenteSqlSettings(True, 1000))

    async def paralelas():
        return await asyncio.gather(
            a.ejecutar({"operacion": "catalogos"}), b.ejecutar({"operacion": "catalogos"})
        )

    resultados = asyncio.run(paralelas())
    assert all(r.ok for r in resultados)
    assert len({r.id_solicitud for r in resultados}) == 2
    assert len({pid for pid, _, _ in observadas}) == len({s for _, _, s in observadas}) == 2
    assert {timeout for _, timeout, _ in observadas} == {"500ms", "1s"}


def test_mismos_datos_que_http(herramienta, db_url):
    app = create_app(Settings(db_url))
    with TestClient(app) as client:
        for solicitud, path in [
            ({"operacion": "catalogos"}, "/api/v1/catalogos"),
            ({"operacion": "listar", "ugel": "UGEL-DEMO-A"}, "/api/v1/plazas?ugel=UGEL-DEMO-A"),
            ({"operacion": "detalle", "id": "demo-001"}, "/api/v1/plazas/demo-001"),
        ]:
            response = client.get(path)
            resultado = ejecutar(herramienta, solicitud)
            assert response.status_code == 200 and resultado.ok
            assert resultado.datos.model_dump(mode="json") == response.json()

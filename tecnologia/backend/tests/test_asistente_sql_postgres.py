"""Aceptacion de la herramienta con PostgreSQL 16/pgvector real, sin LLM."""

import asyncio
import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path
from threading import Barrier, Event

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.orm import Session
from willakuy_backend import plazas, rag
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


def test_asistente_http_con_postgresql_real(db, db_url, monkeypatch, assert_schema):
    monkeypatch.setenv("ASISTENTE_SQL_HABILITADO", "true")
    monkeypatch.setenv("ASISTENTE_SQL_STATEMENT_TIMEOUT_MS", "100")
    app = create_app(Settings(db_url))
    ruta = "/api/v1/asistente/plazas"
    with TestClient(app) as client:
        for consulta, operacion, get in [
            ("¿Qué UGEL están disponibles?", "catalogos", "/api/v1/catalogos"),
            ("plazas vigentes en UGEL-DEMO-A", "listar", "/api/v1/plazas?ugel=UGEL-DEMO-A"),
            ("detalle demo-vencida", "detalle", "/api/v1/plazas/demo-vencida"),
        ]:
            response = client.post(ruta, json={"consulta": f"  {consulta}  "})
            assert response.status_code == 200
            assert_schema(response.json(), "RespuestaAsistentePlazas")
            assert response.json() == {
                "consulta": consulta,
                "estado": "resultado",
                "operacion": operacion,
                "origen": "SQL",
                "datos": client.get(get).json(),
            }
        vacio = client.post(ruta, json={"consulta": "plazas vigentes en UGEL-DEMO-Z"})
        assert vacio.status_code == 200
        assert vacio.json()["datos"] == {"total": 0, "pagina": 1, "tamano": 20, "plazas": []}

        errores = []
        for identificador in ("demo-privada", "demo-inexistente"):
            response = client.post(ruta, json={"consulta": f"detalle {identificador}"})
            assert response.status_code == 404
            error = response.json()
            assert error.pop("id_solicitud") == response.headers["X-Request-ID"]
            errores.append(error)
        assert (
            errores[0]
            == errores[1]
            == {"codigo": "NO_ENCONTRADO", "mensaje": "Plaza no encontrada."}
        )

        with monkeypatch.context() as parche:

            def lenta(session):
                session.execute(text("SELECT pg_sleep(0.3)"))

            parche.setattr(plazas, "catalogos", lenta)
            response = client.post(ruta, json={"consulta": "¿Qué UGEL están disponibles?"})
            assert response.status_code == 504
            assert response.json()["codigo"] == "TIEMPO_AGOTADO"

        with database_unavailable(db_url):
            response = client.post(ruta, json={"consulta": "plazas vigentes"})
            assert response.status_code == 503
            assert response.json()["codigo"] == "SERVICIO_NO_DISPONIBLE"
        assert client.get("/api/v1/salud").status_code == 200
        assert client.post(ruta, json={"consulta": "plazas vigentes"}).status_code == 200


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


@pytest.mark.parametrize("fallar", [False, True], ids=["preparando", "fallido"])
def test_sql_real_independiente_de_e5_controlado(db, db_url, herramienta, monkeypatch, fallar):
    """PostgreSQL real con preparación controlada; no acepta el modelo real."""
    entrada, liberar = Event(), Event()

    class PreparacionControlada:
        async def preparar(self):
            entrada.set()
            assert await asyncio.to_thread(liberar.wait, 10)
            if fallar:
                raise RuntimeError("secreto-SINTETICO")

    monkeypatch.setattr(
        rag,
        "cargar_proveedor",
        lambda _: rag.ProveedorRag(PreparacionControlada(), RuntimeError),
    )
    app = create_app(Settings(db_url))
    with TestClient(app) as client:
        try:
            assert entrada.wait(5)
            if fallar:
                liberar.set()

                async def esperar():
                    await app.state.documental.tarea

                client.portal.call(esperar)
                assert app.state.documental.estado == "fallido"
            assert client.get("/api/v1/salud").json() == {"estado": "disponible"}
            for solicitud, path in [
                ({"operacion": "catalogos"}, "/api/v1/catalogos"),
                ({"operacion": "listar"}, "/api/v1/plazas"),
                ({"operacion": "detalle", "id": "demo-001"}, "/api/v1/plazas/demo-001"),
            ]:
                response = client.get(path)
                resultado = ejecutar(herramienta, solicitud)
                assert response.status_code == 200 and resultado.ok
                assert response.json() == resultado.datos.model_dump(mode="json")
            for path in ["disponibilidad", "buscar?q=a"]:
                assert client.get("/api/v1/documentos/" + path).status_code == 503
        finally:
            liberar.set()


@pytest.mark.real_model
def test_ciclo_http_con_motor_real_y_db_recuperada_sin_recarga(db, db_url, monkeypatch, tmp_path):
    """Aceptación J3 exige H1/H2 reales; falla, sin skip, si faltan métodos/modelo."""
    from willakuy_rag.retrieval import Retriever

    manifest = os.environ.get("RAG_TEST_MODEL_MANIFEST")
    assert manifest, "Configure RAG_TEST_MODEL_MANIFEST; no se omite aceptación real"
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("RAG_MODEL_MANIFEST", manifest)
    monkeypatch.setenv("RAG_CORPUS", "piloto")
    cargas = []
    preparar_real = Retriever.preparar

    async def observar_preparacion(self):
        await preparar_real(self)
        cargas.append(self)

    monkeypatch.setattr(Retriever, "preparar", observar_preparacion)
    settings = Settings(db_url, "willakuy_rag.retrieval:crear_retriever")
    app = create_app(settings)

    def consultar_sql():
        # El Engine de producción usa pool_pre_ping. El fixture db mantiene
        # deliberadamente otro pool para sus aserciones de persistencia.
        herramienta = HerramientaSqlAsistente(app.state.engine, AsistenteSqlSettings(True))
        return ejecutar(herramienta, {"operacion": "listar"})

    def esperar(client, app):
        async def tarea():
            await asyncio.wait_for(asyncio.shield(app.state.documental.tarea), 120)

        client.portal.call(tarea)

    with TestClient(app) as client:
        esperar(client, app)
        assert client.get("/api/v1/documentos/disponibilidad").status_code == 200
        assert client.get("/api/v1/documentos/buscar?q=formulario").json() == {
            "consulta": "formulario",
            "resultados": [],
        }
        vacio = client.post("/api/v1/documentos/responder", json={"consulta": "formulario"})
        assert vacio.status_code == 200 and vacio.json() == {
            "consulta": "formulario",
            "estado": "sin_evidencia",
            "afirmaciones": [],
            "fuentes": [],
        }
        metadata = json.loads(
            (ROOT / "tecnologia/rag/tests/fixtures/api.json").read_text(encoding="utf-8")
        )["documento"]
        ingesta = subprocess.run(
            [
                sys.executable,
                "-m",
                "willakuy_rag.cli",
                "ingerir",
                str(ROOT / "tecnologia/rag/tests/fixtures/convocatoria-sintetica.pdf"),
                "--documento-id",
                metadata["documento_id"],
                "--titulo",
                metadata["titulo"],
                "--fuente-url",
                metadata["fuente_url"],
            ],
            env=os.environ.copy(),
            capture_output=True,
        )
        assert ingesta.returncode == 0, "Fallo la ingesta sintética en proceso separado"
        assert client.get("/api/v1/documentos/disponibilidad").status_code == 200
        response = client.get(
            "/api/v1/documentos/buscar", params={"q": "Qué formulario se requiere para postular?"}
        )
        assert response.status_code == 200
        resultados = response.json()["resultados"]
        assert any(r["pagina"] == 2 and "DEMO-A" in r["texto"] for r in resultados)
        assert all(
            r["documento_id"] == metadata["documento_id"]
            and r["version"] == metadata["version"]
            and r["fuente_url"] == metadata["fuente_url"]
            for r in resultados
        )
        degradada = client.post(
            "/api/v1/documentos/responder",
            json={"consulta": "Qué formulario se requiere para postular?"},
        )
        assert degradada.status_code == 503
        assert degradada.json()["codigo"] == "GENERACION_NO_DISPONIBLE"
        fuentes = degradada.json()["fuentes"]
        assert len(fuentes) == len(resultados)
        for fuente, fragmento in zip(fuentes, resultados, strict=True):
            assert {k: v for k, v in fuente.items() if k != "cita_id"} == {
                k: v for k, v in fragmento.items() if k != "puntuacion"
            }
        assert client.get("/api/v1/salud").status_code == 200
        assert client.get("/api/v1/plazas").status_code == 200
        assert consultar_sql().ok
        proveedor = app.state.documental.proveedor
        assert len(cargas) == 1 and cargas[0] is proveedor.retriever
        with database_unavailable(db_url):
            for path in ["salud", "documentos/disponibilidad", "documentos/buscar?q=a"]:
                assert client.get("/api/v1/" + path).status_code == 503
            caida = client.post("/api/v1/documentos/responder", json={"consulta": "a"})
            assert caida.status_code == 503 and caida.json()["fuentes"] == []
        assert client.get("/api/v1/salud").status_code == 200
        assert client.get("/api/v1/documentos/disponibilidad").status_code == 200
        assert app.state.documental.proveedor is proveedor and len(cargas) == 1
        assert consultar_sql().ok

    monkeypatch.setenv("RAG_MODEL_MANIFEST", str(tmp_path / "manifiesto-ausente.json"))
    with TestClient(app) as client:
        esperar(client, app)
        assert client.get("/api/v1/documentos/disponibilidad").status_code == 503
        assert client.get("/api/v1/salud").status_code == 200
        assert consultar_sql().ok
        assert client.get("/api/v1/documentos/buscar?q=&limite=0").status_code == 422
        assert len(cargas) == 1
    monkeypatch.setenv("RAG_MODEL_MANIFEST", manifest)
    with TestClient(app) as client:
        esperar(client, app)
        assert client.get("/api/v1/documentos/disponibilidad").status_code == 200
        assert len(cargas) == 2 and cargas[1] is not cargas[0]

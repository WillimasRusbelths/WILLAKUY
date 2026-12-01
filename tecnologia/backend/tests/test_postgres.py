import asyncio
import csv
import os
import subprocess
import sys
from datetime import UTC, date, datetime
from io import BytesIO
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, inspect, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from willakuy_backend import catalogo_publicaciones, plazas
from willakuy_backend.api import create_app
from willakuy_backend.config import Settings
from willakuy_backend.db import PlazaRegistro
from willakuy_backend.importador import importar_csv

from tecnologia.backend.tests.verificacion_restauracion import (
    comparar_plaza_restaurada,
    consultar_plaza,
    verificar_esquema_restaurado,
)

BACKEND = Path(__file__).resolve().parents[1]
FIXTURES = BACKEND.parent / "rag/tests/fixtures"
pytestmark = pytest.mark.postgres


@pytest.fixture(scope="module")
def engine():
    url = os.environ.get("WILLAKUY_TEST_DATABASE_URL")
    if not url:
        pytest.fail("Configure WILLAKUY_TEST_DATABASE_URL con una DB dedicada que termine en _test")
    parsed = make_url(url)
    if parsed.drivername != "postgresql+psycopg" or not parsed.database.endswith("_test"):
        pytest.fail("Se exige una DB PostgreSQL dedicada con nombre terminado en _test")
    engine = create_engine(url)
    with engine.connect() as conn:
        tablas = inspect(conn).get_table_names()
        if tablas:
            pytest.fail("La DB de integracion debe estar vacia; no se borran tablas existentes")
    # Migrar de cero usando el mismo entrypoint y configuracion del operador.
    entorno = os.environ | {"DATABASE_URL": url}
    resultado = subprocess.run(
        [
            sys.executable,
            "-m",
            "alembic",
            "upgrade",
            "head",
        ],
        cwd=BACKEND,
        env=entorno,
        capture_output=True,
        text=True,
    )
    assert resultado.returncode == 0, "Fallo la migracion desde DB limpia"
    with engine.connect() as conn:
        assert set(inspect(conn).get_table_names()) == {
            "plaza",
            "alembic_version",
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
        assert (
            conn.scalar(text("SELECT version_num FROM alembic_version"))
            == "0007_acceso_administrativo"
        )
    comprobacion = subprocess.run(
        [sys.executable, "-m", "alembic", "check"],
        cwd=BACKEND,
        env=entorno,
        capture_output=True,
        text=True,
    )
    assert comprobacion.returncode == 0, "Autogenerate no debe eliminar las tablas RAG"
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine):
    # Solo vacia la tabla creada por esta suite en su DB dedicada.
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE plaza"))
    yield engine


@pytest.fixture
def pgclient(db):
    settings = Settings(os.environ["WILLAKUY_TEST_DATABASE_URL"])
    app = create_app(settings)
    app.dependency_overrides[plazas.hoy_lima] = lambda: date(2030, 1, 15)
    with TestClient(app) as client:
        yield client


def cargar(db):
    with Session(db) as session:
        return importar_csv(session, FIXTURES / "plazas-sinteticas.csv")


def escribir_csv(tmp_path, filas):
    with (FIXTURES / "plazas-sinteticas.csv").open(encoding="utf-8", newline="") as stream:
        plantilla = list(csv.DictReader(stream))
    path = tmp_path / "plazas.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=plantilla[0].keys())
        writer.writeheader()
        writer.writerows(filas(plantilla))
    return path


def test_migracion_y_salud(pgclient, assert_schema):
    response = pgclient.get("/api/v1/salud")
    assert response.status_code == 200
    assert_schema(response.json(), "Salud")


def test_perfil_documental_sql_desde_api(db, monkeypatch, assert_schema):
    from pypdf import PdfWriter
    from willakuy_rag.recuperacion_sql import RecuperadorSql
    from willakuy_rag.utils import PdfIngestionError

    url = os.environ["WILLAKUY_TEST_DATABASE_URL"]
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("RAG_CORPUS", "piloto-sql-test")
    monkeypatch.delenv("RAG_MODEL_MANIFEST", raising=False)
    recuperador = RecuperadorSql(url, "piloto-sql-test")
    fuente = "https://example.org/convocatoria-sintetica.pdf"
    datos = {
        "documento_id": "escaner-demo-sql",
        "titulo": "Convocatoria sintética de prueba",
        "numero": "N.º DEMO-18",
        "fuente_url": fuente,
    }

    def pdf(ancho):
        escritor = PdfWriter()
        escritor.add_blank_page(width=ancho, height=72)
        escritor.add_blank_page(width=ancho, height=72)
        archivo = BytesIO()
        escritor.write(archivo)
        return archivo.getvalue()

    async def incorporar():
        await recuperador.preparar()
        assert await recuperador.buscar("requisitos") == []
        llamadas = []
        inicio_ocr, terminar_ocr = asyncio.Event(), asyncio.Event()

        async def ocr(original):
            llamadas.append(original)
            inicio_ocr.set()
            await terminar_ocr.wait()
            return [
                {"pagina": 1, "texto": "Requisitos de postulación", "requiere_revision": False},
                {"pagina": 2, "texto": "Plazo de recepción pendiente", "requiere_revision": True},
            ]

        original = pdf(72)
        primera = asyncio.create_task(
            recuperador.incorporar(original, **datos, extraer_paginas=ocr)
        )
        await asyncio.wait_for(inicio_ocr.wait(), 5)
        repetida = await recuperador.incorporar(original, **datos, extraer_paginas=ocr)
        assert repetida["estado"] == "pendiente_ocr" and repetida["reutilizada"]
        terminar_ocr.set()
        version = await primera
        assert version["estado"] == "extraida" and not version["reutilizada"]
        repetida = await recuperador.incorporar(original, **datos, extraer_paginas=ocr)
        assert repetida["estado"] == "extraida" and repetida["reutilizada"]
        assert llamadas == [original]
        assert await recuperador.buscar("requisitos") == []
        await recuperador.publicar(datos["documento_id"], version["version"], [1])
        assert await recuperador.buscar("recepción") == []

        pregunta = await recuperador.buscar("¿Cuáles son los papeles que debo presentar?")
        assert [(r["pagina"], r["version"]) for r in pregunta] == [(1, version["version"])]
        por_numero = await recuperador.buscar("Busca resolución DEMO-18.")
        assert [(r["pagina"], r["version"]) for r in por_numero] == [(1, version["version"])]
        assert await recuperador.buscar("¿Cuál es la remuneración?") == []

        async def ocr_incompleto(_):
            return [{"pagina": 1, "texto": "Datos nuevos", "requiere_revision": False}]

        actualizado = pdf(73)
        fallida = await recuperador.incorporar(actualizado, **datos, extraer_paginas=ocr_incompleto)
        assert fallida["estado"] == "respuesta_invalida"
        anterior = (await recuperador.buscar("DEMO-18"))[0]
        assert anterior["version"] == version["version"]
        assert anterior["pagina"] == 1 and anterior["fuente_url"] == fuente

        corregida = await recuperador.incorporar(
            actualizado, **datos, extraer_paginas=ocr, reintentar=True
        )
        assert corregida["estado"] == "extraida"
        with pytest.raises(PdfIngestionError, match="no existe"):
            await recuperador.publicar(datos["documento_id"], corregida["version"], [1, 3])
        assert (await recuperador.buscar("DEMO-18"))[0]["version"] == version["version"]
        await recuperador.publicar(datos["documento_id"], corregida["version"], [2])
        assert await recuperador.buscar("requisitos") == []
        por_texto = await recuperador.buscar("recepción")
        assert [(pasaje["pagina"], pasaje["version"]) for pasaje in por_texto] == [
            (2, corregida["version"])
        ]
        assert await RecuperadorSql(url, "otro-corpus").buscar("DEMO-18") == []
        return corregida["version"]

    version_publicada = asyncio.run(incorporar())
    cargar(db)
    app = create_app(Settings(url, rag_factory="willakuy_rag.recuperacion_sql:crear_retriever"))
    app.dependency_overrides[plazas.hoy_lima] = lambda: date(2030, 1, 15)
    with TestClient(app) as cliente:

        async def preparar():
            await app.state.documental.tarea

        cliente.portal.call(preparar)
        rutas = "/api/v1/documentos"
        assert cliente.get(f"{rutas}/disponibilidad").json() == {"estado": "disponible"}
        respuesta = cliente.get(f"{rutas}/buscar", params={"q": "DEMO-18"})
        assert respuesta.status_code == 200
        assert_schema(respuesta.json(), "BusquedaDocumental")
        (resultado,) = respuesta.json()["resultados"]
        assert (resultado["pagina"], resultado["version"], resultado["fuente_url"]) == (
            2,
            version_publicada,
            fuente,
        )
        degradada = cliente.post(f"{rutas}/responder", json={"consulta": "DEMO-18"})
        assert degradada.status_code == 503
        assert degradada.json()["fuentes"][0]["version"] == version_publicada
        assert cliente.get("/api/v1/plazas").json()["total"] > 0


def sembrar_version_catalogo(
    session, documento, version, *, corpus="catalogo-demo", activo=True, revisada=True, numero=None
):
    datos = {
        "corpus": corpus,
        "documento": documento,
        "version": version,
        "titulo": f"Documento sintético {documento}",
        "fuente": f"https://example.org/{documento}-{version[:2]}.pdf",
        "activo": activo,
        "revisada": revisada,
        "numero": numero,
    }
    session.execute(
        text("""
        INSERT INTO documento_sql_version
            (corpus, documento_id, version, titulo, fuente_url, numero_normalizado,
             paginas, estado, activo)
        VALUES (:corpus, :documento, :version, :titulo, :fuente, :numero,
                1, 'extraida', :activo)
        """),
        datos,
    )
    session.execute(
        text("""
        INSERT INTO documento_sql_pagina
            (corpus, documento_id, version, pagina, texto, requiere_revision, revisada)
        VALUES (:corpus, :documento, :version, 1,
                'Contenido sintético para comprobar adjudicación', false, :revisada)
        """),
        datos,
    )


def test_catalogo_filtros_y_paginacion(engine):
    with Session(engine) as session, session.begin():
        corpus = "catalogo-listado"
        with pytest.raises(IntegrityError), session.begin_nested():
            catalogo_publicaciones.registrar_publicacion(
                session,
                corpus,
                "opciones",
                "doc-reservado",
                tipo="Convocatoria",
                fecha_publicacion=date(2026, 11, 26),
            )
        for orden in range(21):
            documento = f"documento-{orden:02}"
            sembrar_version_catalogo(
                session, documento, f"{orden:064x}", corpus=corpus, numero=f"demo{orden:02}"
            )
            catalogo_publicaciones.registrar_publicacion(
                session,
                corpus,
                f"pub-{orden:02}",
                documento,
                tipo="Convocatoria",
                fecha_publicacion=date(2026, 11, 26),
                ugel="Huamanga" if orden == 0 else None,
                publica=True,
            )

        catalogo = catalogo_publicaciones
        consulta = catalogo.listar(session, corpus, q="adjudicación")
        assert (consulta["pagina"], consulta["tamano"], consulta["total"]) == (1, 20, 21)
        assert [fila["id"] for fila in consulta["items"]] == [f"pub-{i:02}" for i in range(20)]
        assert [fila["id"] for fila in catalogo.listar(session, corpus, pagina=2)["items"]] == [
            "pub-20"
        ]
        assert catalogo.listar(session, corpus, pagina=3) == {
            "items": [],
            "pagina": 3,
            "tamano": 20,
            "total": 21,
        }
        filtrada = catalogo.listar(
            session,
            corpus,
            q="N.º DEMO-00",
            tipo="Convocatoria",
            anio=2026,
            ugel="Huamanga",
        )
        assert [fila["id"] for fila in filtrada["items"]] == ["pub-00"]
        assert catalogo.listar(session, corpus, anio=2025)["total"] == 0
        assert catalogo.opciones(session, corpus) == {
            "tipos": ["Convocatoria"],
            "anios": [2026],
            "ugels": ["Huamanga"],
        }
        assert catalogo.opciones(session, "otro-corpus") == {"tipos": [], "anios": [], "ugels": []}


def test_catalogo_relaciones_visibles_y_resolucion_de_cita_historica(engine, assert_schema):
    with Session(engine) as session, session.begin():
        catalogo = catalogo_publicaciones
        corpus = "catalogo-demo"
        previa, actual, pendiente, errata, privada = (caracter * 64 for caracter in "abcde")
        sembrar_version_catalogo(session, "cronograma", previa, activo=False)
        sembrar_version_catalogo(session, "cronograma", actual)
        sembrar_version_catalogo(session, "cronograma", pendiente, activo=False, revisada=False)
        sembrar_version_catalogo(session, "fe-erratas", errata)
        sembrar_version_catalogo(session, "borrador", privada)

        for publicacion, documento, tipo, visible in (
            ("pub-cronograma", "cronograma", "Convocatoria", True),
            ("pub-correccion", "fe-erratas", "Fe de erratas", True),
            ("pub-borrador", "borrador", "Borrador", False),
        ):
            catalogo.registrar_publicacion(
                session,
                corpus,
                publicacion,
                documento,
                tipo=tipo,
                fecha_publicacion=date(2026, 11, 26),
                publica=visible,
            )
        catalogo.vincular(session, corpus, "pub-cronograma", "pub-correccion")
        catalogo.vincular(session, corpus, "pub-correccion", "pub-cronograma")
        catalogo.vincular(session, corpus, "pub-cronograma", "pub-borrador")

        ficha = catalogo.desde_documento(session, corpus, "cronograma", previa)
        assert ficha == catalogo.detalle(session, corpus, "pub-cronograma")
        assert ficha["version"] == actual
        assert ficha["fuente_url"] == "https://example.org/cronograma-bb.pdf"
        assert [relacion["id"] for relacion in ficha["relacionadas"]] == ["pub-correccion"]
        assert ficha["relacionadas"][0]["fuente_url"] == "https://example.org/fe-erratas-dd.pdf"
        assert catalogo.detalle(session, corpus, "pub-correccion")["relacionadas"][0]["id"] == (
            "pub-cronograma"
        )
        assert catalogo.desde_documento(session, corpus, "cronograma", pendiente) is None
        assert catalogo.desde_documento(session, corpus, "cronograma", errata) is None
        assert catalogo.desde_documento(session, corpus, "borrador", privada) is None
        assert catalogo.detalle(session, "otro-corpus", "pub-cronograma") is None

    app = create_app(Settings(os.environ["WILLAKUY_TEST_DATABASE_URL"], rag_corpus=corpus))
    with TestClient(app) as cliente:
        raiz = "/api/v1/publicaciones"
        opciones = cliente.get(f"{raiz}/opciones")
        assert opciones.status_code == 200
        assert_schema(opciones.json(), "OpcionesPublicaciones")
        assert opciones.json() == {
            "tipos": ["Convocatoria", "Fe de erratas"],
            "anios": [2026],
            "ugels": [],
        }
        listado = cliente.get(raiz, params={"tipo": "Convocatoria", "anio": 2026, "pagina": 1})
        assert listado.status_code == 200
        assert_schema(listado.json(), "PaginaPublicaciones")
        assert [item["id"] for item in listado.json()["items"]] == ["pub-cronograma"]
        vacio = cliente.get(raiz, params={"pagina": 3})
        assert vacio.json() == {"items": [], "pagina": 3, "tamano": 20, "total": 2}

        detalle = cliente.get(f"{raiz}/pub-cronograma")
        historica = cliente.get(
            f"{raiz}/desde-documento", params={"documento_id": "cronograma", "version": previa}
        )
        assert detalle.status_code == historica.status_code == 200
        assert_schema(historica.json(), "FichaPublicacion")
        assert detalle.json() == historica.json()
        assert historica.json()["version"] == actual
        assert historica.json()["relacionadas"][0]["id"] == "pub-correccion"
        for respuesta in (
            cliente.get(f"{raiz}/pub-borrador"),
            cliente.get(
                f"{raiz}/desde-documento",
                params={"documento_id": "cronograma", "version": pendiente},
            ),
        ):
            assert respuesta.status_code == 404
            assert respuesta.json()["codigo"] == "NO_ENCONTRADO"
            assert respuesta.json()["id_solicitud"] == respuesta.headers["X-Request-ID"]


def test_compatibilidad_del_esquema_restaurado(engine):
    with engine.connect() as conn:
        vector = conn.scalar(text("SELECT extversion FROM pg_extension WHERE extname = 'vector'"))
        assert vector
        reporte = verificar_esquema_restaurado(conn, pgvector_esperado=vector)
    assert reporte == {"alembic": ["0007_acceso_administrativo"], "pgvector": vector}


def test_compatibilidad_rechaza_pgvector_distinto(engine):
    with engine.connect() as conn, pytest.raises(ValueError, match="pgvector"):
        verificar_esquema_restaurado(conn, pgvector_esperado="0.0.0")


def test_compatibilidad_rechaza_revision_ajena(engine):
    with engine.connect() as conn:
        with conn.begin() as transaccion:
            vector = conn.scalar(
                text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
            )
            assert vector
            conn.execute(text("UPDATE alembic_version SET version_num = '0000_incompatible'"))
            with pytest.raises(ValueError, match="Alembic"):
                verificar_esquema_restaurado(conn, pgvector_esperado=vector)
            transaccion.rollback()


def test_consultar_plaza_para_restauracion(db):
    cargar(db)
    url = db.url.render_as_string(hide_password=False)
    resultado = consultar_plaza(url, plaza_id="demo-001", hoy=date(2030, 1, 15))
    with (FIXTURES / "plazas-sinteticas.csv").open(encoding="utf-8", newline="") as stream:
        esperada = next(fila for fila in csv.DictReader(stream) if fila["id"] == "demo-001")
    esperada.pop("publica")
    assert resultado == {"salud_http": 200, "detalle_http": 200, "plaza": esperada}


def test_comparacion_rechaza_usar_la_misma_base_para_origen_y_destino(engine):
    url = engine.url.render_as_string(hide_password=False)
    with pytest.raises(ValueError, match="bases distintas"):
        comparar_plaza_restaurada(url, url, plaza_esperada={}, hoy=date(2030, 1, 15))


def test_importacion_repetida_y_fuente(db):
    reporte = cargar(db)
    assert (reporte["aceptadas"], reporte["existentes"], reporte["rechazadas"]) == (4, 0, 1)
    assert reporte["filas"][-1] == {
        "fila": 6,
        "resultado": "rechazada",
        "motivo": "Campos invalidos: fuente_url",
    }
    reporte = cargar(db)
    assert (reporte["aceptadas"], reporte["existentes"], reporte["rechazadas"]) == (0, 4, 1)
    with Session(db) as session:
        assert session.scalar(select(func.count()).select_from(PlazaRegistro)) == 4
        assert session.get(PlazaRegistro, "demo-invalida") is None


def test_listado_filtros_privacidad_y_detalle(db, pgclient, assert_schema):
    cargar(db)
    response = pgclient.get("/api/v1/plazas")
    assert response.status_code == 200
    assert_schema(response.json(), "ListadoPlazas")
    assert [p["id"] for p in response.json()["plazas"]] == ["demo-001", "demo-002"]
    assert response.json()["total"] == 2
    assert all("publica" not in plaza for plaza in response.json()["plazas"])
    assert pgclient.get("/api/v1/catalogos").json() == {"ugels": ["UGEL-DEMO-A", "UGEL-DEMO-B"]}
    filtrada = pgclient.get("/api/v1/plazas?ugel=UGEL-DEMO-A").json()
    assert filtrada["total"] == 1 and filtrada["plazas"][0]["id"] == "demo-001"
    for ugel in ["no-existe", "", "' OR 1=1 --"]:
        assert pgclient.get("/api/v1/plazas", params={"ugel": ugel}).json()["total"] == 0
    pagina = pgclient.get("/api/v1/plazas?pagina=2").json()
    assert pagina == {"total": 2, "pagina": 2, "tamano": 20, "plazas": []}
    for identificador in ["demo-001", "demo-vencida"]:
        response = pgclient.get(f"/api/v1/plazas/{identificador}")
        assert response.status_code == 200
        assert_schema(response.json(), "Plaza")
        assert response.json()["id"] == identificador
    for identificador in ["demo-privada", "no-existe"]:
        response = pgclient.get(f"/api/v1/plazas/{identificador}")
        assert response.status_code == 404
        assert_schema(response.json(), "Error")


def test_vigencia_en_limite_y_cerrada(db, pgclient):
    cargar(db)
    with Session(db) as session, session.begin():
        uno = session.get(PlazaRegistro, "demo-001")
        uno.fecha_publicacion = date(2030, 1, 1)
        uno.fecha_cierre = date(2030, 1, 15)
        dos = session.get(PlazaRegistro, "demo-002")
        dos.fecha_publicacion = date(2030, 1, 1)
        dos.fecha_cierre = date(2030, 1, 14)
        vencida = session.get(PlazaRegistro, "demo-vencida")
        vencida.estado = "CERRADA"
    assert [p["id"] for p in pgclient.get("/api/v1/plazas").json()["plazas"]] == ["demo-001"]
    assert pgclient.get("/api/v1/plazas/demo-002").json()["estado"] == "VENCIDA"
    assert pgclient.get("/api/v1/plazas/demo-vencida").json()["estado"] == "CERRADA"


def test_paginacion_y_orden_estables(db, pgclient, tmp_path):
    archivo = escribir_csv(
        tmp_path,
        lambda datos: [
            datos[0]
            | {
                "id": f"p-{i:02}",
                "codigo": f"C-{i:02}",
                "fecha_publicacion": "2030-01-14" if i < 2 else "2030-01-15",
            }
            for i in range(23)
        ],
    )
    with Session(db) as session:
        importar_csv(session, archivo)
    primera = pgclient.get("/api/v1/plazas").json()
    segunda = pgclient.get("/api/v1/plazas?pagina=2").json()
    assert primera["total"] == segunda["total"] == 23
    assert len(primera["plazas"]) == 20 and len(segunda["plazas"]) == 3
    ids = [p["id"] for p in primera["plazas"] + segunda["plazas"]]
    assert ids == [f"p-{i:02}" for i in range(2, 23)] + ["p-00", "p-01"]


def test_simulacion_y_duplicada_en_archivo(db, tmp_path):
    archivo = escribir_csv(tmp_path, lambda datos: [datos[0], datos[0]])
    with Session(db) as session:
        reporte = importar_csv(session, archivo, simulacion=True)
    assert (reporte["aceptadas"], reporte["existentes"]) == (1, 1)
    with Session(db) as session:
        assert session.scalar(select(func.count()).select_from(PlazaRegistro)) == 0


def test_actualizacion_no_borra_y_colision_rechazada(db, tmp_path):
    cargar(db)
    archivo = escribir_csv(
        tmp_path,
        lambda datos: [
            datos[0] | {"estado": "CERRADA"},
            datos[1] | {"id": "demo-001"},
            datos[1] | {"publica": "yes"},
            datos[1] | {"fecha_cierre": "2020-01-01"},
        ],
    )
    with Session(db) as session:
        reporte = importar_csv(session, archivo)
    assert reporte["existentes"] == 1 and reporte["rechazadas"] == 3
    with Session(db) as session:
        assert session.get(PlazaRegistro, "demo-001").estado == "CERRADA"
        assert session.scalar(select(func.count()).select_from(PlazaRegistro)) == 4


def test_error_de_db_revierte_transaccion(db, tmp_path, monkeypatch):
    archivo = escribir_csv(tmp_path, lambda datos: datos[:2])
    with Session(db) as session:
        flush_real = session.flush

        def fallar_al_segundo(*args, **kwargs):
            if any(p.id == "demo-002" for p in session.new):
                raise IntegrityError("no imprimir", {}, Exception("secreto"))
            return flush_real(*args, **kwargs)

        monkeypatch.setattr(session, "flush", fallar_al_segundo)
        with pytest.raises(IntegrityError):
            importar_csv(session, archivo)
    with Session(db) as session:
        assert session.scalar(select(func.count()).select_from(PlazaRegistro)) == 0


def test_hoy_usa_lima(monkeypatch):
    class Reloj:
        @classmethod
        def now(cls, tz):
            # En UTC ya es 16; en Lima sigue siendo 15.
            return datetime(2030, 1, 16, 2, tzinfo=UTC).astimezone(tz)

    monkeypatch.setattr(plazas, "datetime", Reloj)
    assert plazas.hoy_lima() == date(2030, 1, 15)


def test_seguimientos_aislados_por_instalacion_e_idempotentes(engine, assert_schema):
    corpus = "seguimiento-demo"
    convocatoria, errata, privada = (caracter * 64 for caracter in "123")
    with Session(engine) as session, session.begin():
        sembrar_version_catalogo(session, "cronograma", convocatoria, corpus=corpus)
        sembrar_version_catalogo(session, "fe-erratas", errata, corpus=corpus)
        sembrar_version_catalogo(session, "borrador", privada, corpus=corpus)
        for publicacion, documento, tipo, visible in (
            ("pub-cronograma", "cronograma", "Convocatoria", True),
            ("pub-correccion", "fe-erratas", "Fe de erratas", True),
            ("pub-borrador", "borrador", "Borrador", False),
        ):
            catalogo_publicaciones.registrar_publicacion(
                session,
                corpus,
                publicacion,
                documento,
                tipo=tipo,
                fecha_publicacion=date(2026, 11, 26),
                publica=visible,
            )

    app = create_app(Settings(os.environ["WILLAKUY_TEST_DATABASE_URL"], rag_corpus=corpus))
    with TestClient(app) as cliente:
        registro = cliente.post("/api/v1/instalaciones", json={"transporte": "cabecera"})
        assert registro.status_code == 201
        assert registro.headers["Cache-Control"] == "no-store"
        assert "set-cookie" not in registro.headers
        assert_schema(registro.json(), "Instalacion")
        primera = {"Authorization": "Bearer " + registro.json()["credencial"]}

        web = cliente.post("/api/v1/instalaciones", json={"transporte": "cookie"})
        assert web.status_code == 201
        assert web.json() == {"transporte": "cookie"}
        cookie = web.headers["set-cookie"]
        for atributo in ("HttpOnly", "Secure", "SameSite=strict", "Path=/api/v1"):
            assert atributo.lower() in cookie.lower()
        credencial_web = web.cookies["willakuy_instalacion"]
        # El TestClient usa http://testserver y no reenvía cookies Secure: se envía explícita.
        segunda = {"Cookie": f"willakuy_instalacion={credencial_web}"}

        with engine.connect() as conn:
            hashes = conn.scalars(text("SELECT credencial_hash FROM instalacion")).all()
        assert len(hashes) == 2
        assert all(len(valor) == 32 for valor in hashes)
        assert registro.json()["credencial"].encode() not in hashes

        ruta = "/api/v1/seguimientos/documento/pub-cronograma"
        alta = cliente.put(ruta, headers=primera)
        repetida = cliente.put(ruta, headers=primera)
        assert (alta.status_code, repetida.status_code) == (201, 200)
        assert_schema(alta.json(), "Seguimiento")
        assert alta.json() == repetida.json()
        assert alta.json()["publicacion"]["id"] == "pub-cronograma"
        assert (
            cliente.put(
                "/api/v1/seguimientos/convocatoria/pub-cronograma", headers=primera
            ).status_code
            == 201
        )
        assert (
            cliente.put(
                "/api/v1/seguimientos/documento/pub-correccion", headers=segunda
            ).status_code
            == 201
        )

        with engine.connect() as conn:
            filas = conn.scalar(
                text("""
                SELECT count(*) FROM seguimiento
                WHERE corpus = :corpus AND publicacion_id = 'pub-cronograma'
                  AND alcance = 'documento'
                """),
                {"corpus": corpus},
            )
        assert filas == 1

        propios = cliente.get("/api/v1/seguimientos", headers=primera)
        ajenos = cliente.get("/api/v1/seguimientos", headers=segunda)
        assert propios.status_code == ajenos.status_code == 200
        assert_schema(propios.json(), "ListadoSeguimientos")
        assert sorted(
            (item["alcance"], item["publicacion"]["id"]) for item in propios.json()["items"]
        ) == [("convocatoria", "pub-cronograma"), ("documento", "pub-cronograma")]
        assert [
            (item["alcance"], item["publicacion"]["id"]) for item in ajenos.json()["items"]
        ] == [("documento", "pub-correccion")]

        # La baja de otra instalación no toca los seguimientos de la primera.
        assert cliente.delete(ruta, headers=segunda).status_code == 204
        assert len(cliente.get("/api/v1/seguimientos", headers=primera).json()["items"]) == 2

        for _ in range(2):
            baja = cliente.delete(ruta, headers=primera)
            assert baja.status_code == 204
            assert baja.content == b""
        assert [
            item["alcance"]
            for item in cliente.get("/api/v1/seguimientos", headers=primera).json()["items"]
        ] == ["convocatoria"]

        for privada_o_inexistente in ("pub-borrador", "pub-inexistente"):
            respuesta = cliente.put(
                f"/api/v1/seguimientos/documento/{privada_o_inexistente}", headers=primera
            )
            assert respuesta.status_code == 404
            assert respuesta.json()["codigo"] == "NO_ENCONTRADO"
        assert (
            cliente.put("/api/v1/seguimientos/fecha/pub-cronograma", headers=primera).status_code
            == 422
        )
        desconocida = {"Authorization": "Bearer " + "B" * 43}
        assert cliente.get("/api/v1/seguimientos", headers=desconocida).status_code == 401


def test_avisos_al_publicar_deduplicados_y_bloqueados_por_baja(engine, assert_schema):
    from pypdf import PdfWriter
    from willakuy_rag.recuperacion_sql import RecuperadorSql

    url = os.environ["WILLAKUY_TEST_DATABASE_URL"]
    corpus = "avisos-demo"
    recuperador = RecuperadorSql(url, corpus)

    def pdf(ancho):
        escritor = PdfWriter()
        escritor.add_blank_page(width=ancho, height=72)
        archivo = BytesIO()
        escritor.write(archivo)
        return archivo.getvalue()

    async def ocr(_):
        return [{"pagina": 1, "texto": "Texto sintético de prueba", "requiere_revision": False}]

    def publicar(documento, ancho, *, repetir=False):
        """Incorpora y publica una versión con la operación real del perfil SQL."""

        async def operar():
            version = await recuperador.incorporar(
                pdf(ancho),
                documento_id=documento,
                titulo=f"Documento sintético {documento}",
                numero=None,
                fuente_url=f"https://example.org/{documento}-{ancho}.pdf",
                extraer_paginas=ocr,
            )
            for _ in range(2 if repetir else 1):
                await recuperador.publicar(documento, version["version"], [1])
            return version["version"]

        return asyncio.run(operar())

    publicar("cronograma", 80)
    publicar("fe-erratas", 80)
    with Session(engine) as session, session.begin():
        for publicacion, documento, tipo in (
            ("pub-cronograma", "cronograma", "Convocatoria"),
            ("pub-correccion", "fe-erratas", "Fe de erratas"),
        ):
            catalogo_publicaciones.registrar_publicacion(
                session,
                corpus,
                publicacion,
                documento,
                tipo=tipo,
                fecha_publicacion=date(2026, 11, 26),
                publica=True,
            )

    app = create_app(Settings(url, rag_corpus=corpus))
    with TestClient(app) as cliente:

        def instalar():
            registro = cliente.post("/api/v1/instalaciones", json={"transporte": "cabecera"})
            return {"Authorization": "Bearer " + registro.json()["credencial"]}

        def avisos(cabeceras):
            respuesta = cliente.get("/api/v1/avisos", headers=cabeceras)
            assert respuesta.status_code == 200
            assert_schema(respuesta.json(), "ListadoAvisos")
            return respuesta.json()

        ambos, baja, documento = instalar(), instalar(), instalar()
        raiz = "/api/v1/seguimientos"
        for alcance in ("documento", "convocatoria"):
            assert cliente.put(f"{raiz}/{alcance}/pub-cronograma", headers=ambos).status_code == 201
        assert cliente.put(f"{raiz}/documento/pub-cronograma", headers=baja).status_code == 201
        assert cliente.delete(f"{raiz}/documento/pub-cronograma", headers=baja).status_code == 204
        assert cliente.put(f"{raiz}/documento/pub-correccion", headers=documento).status_code == 201

        # Vincular la fe de erratas, y reintentarlo, avisa una vez a quien sigue la convocatoria.
        for _ in range(2):
            with Session(engine) as session, session.begin():
                catalogo_publicaciones.vincular(session, corpus, "pub-cronograma", "pub-correccion")
        (relacionada,) = avisos(ambos)["items"]
        assert relacionada["motivo"] == "publicacion_relacionada"
        assert relacionada["publicacion"]["id"] == "pub-correccion"
        assert relacionada["relacionada_con"] == "pub-cronograma"
        assert avisos(documento)["total"] == avisos(baja)["total"] == 0

        # Nueva versión de la fe de erratas: su seguidor y el de la convocatoria relacionada.
        errata_v2 = publicar("fe-erratas", 81, repetir=True)
        assert [a["version"] for a in avisos(documento)["items"]] == [errata_v2]
        assert avisos(ambos)["total"] == 2

        # Seguir documento y convocatoria de la misma ficha y reintentar: un único aviso.
        cronograma_v2 = publicar("cronograma", 81, repetir=True)
        historial = avisos(ambos)
        assert (historial["total"], historial["pendientes"]) == (3, 3)
        ultimo = historial["items"][0]
        assert (ultimo["motivo"], ultimo["version"]) == ("nueva_version", cronograma_v2)
        assert ultimo["publicacion"] == {
            **ultimo["publicacion"],
            "id": "pub-cronograma",
            "version": cronograma_v2,
        }
        assert ultimo["leido_en"] is None
        assert avisos(baja)["total"] == 0
        assert avisos(documento)["total"] == 1

        # La lectura es idempotente, propia y se refleja en la siguiente consulta.
        lectura = f"/api/v1/avisos/{ultimo['id']}/lectura"
        assert cliente.put(lectura, headers=documento).status_code == 404
        primera = cliente.put(lectura, headers=ambos)
        repetida = cliente.put(lectura, headers=ambos)
        assert primera.status_code == repetida.status_code == 200
        assert_schema(primera.json(), "Aviso")
        assert primera.json()["leido_en"] is not None
        assert primera.json() == repetida.json()
        assert avisos(ambos)["pendientes"] == 2
        assert cliente.put("/api/v1/avisos/999999/lectura", headers=ambos).status_code == 404

        # Retirar todos los seguimientos aplicables impide avisos futuros y conserva el historial.
        for alcance in ("documento", "convocatoria"):
            assert (
                cliente.delete(f"{raiz}/{alcance}/pub-cronograma", headers=ambos).status_code == 204
            )
        publicar("cronograma", 82)
        publicar("fe-erratas", 82)
        assert [a["id"] for a in avisos(ambos)["items"]] == [a["id"] for a in historial["items"]]
        assert avisos(documento)["total"] == 2
        assert (
            cliente.get("/api/v1/avisos", params={"pagina": 2}, headers=ambos).json()["items"] == []
        )

    with engine.connect() as conn:
        claves = conn.scalars(
            text("SELECT clave FROM aviso_evento WHERE corpus = :corpus ORDER BY id"),
            {"corpus": corpus},
        ).all()
    assert len(claves) == len(set(claves)) == 6


def test_aviso_de_relacion_al_hacer_publica_una_ficha_vinculada(engine, assert_schema):
    corpus = "avisos-privada"
    convocatoria, errata = (caracter * 64 for caracter in "45")

    def registrar(session, publicacion, documento, tipo, publica):
        catalogo_publicaciones.registrar_publicacion(
            session,
            corpus,
            publicacion,
            documento,
            tipo=tipo,
            fecha_publicacion=date(2026, 11, 29),
            publica=publica,
        )

    with Session(engine) as session, session.begin():
        sembrar_version_catalogo(session, "cronograma", convocatoria, corpus=corpus)
        sembrar_version_catalogo(session, "fe-erratas", errata, corpus=corpus)
        registrar(session, "pub-cronograma", "cronograma", "Convocatoria", True)
        registrar(session, "pub-correccion", "fe-erratas", "Fe de erratas", False)

    app = create_app(Settings(os.environ["WILLAKUY_TEST_DATABASE_URL"], rag_corpus=corpus))
    with TestClient(app) as cliente:
        registro = cliente.post("/api/v1/instalaciones", json={"transporte": "cabecera"})
        seguidor = {"Authorization": "Bearer " + registro.json()["credencial"]}
        ruta = "/api/v1/seguimientos/convocatoria/pub-cronograma"
        assert cliente.put(ruta, headers=seguidor).status_code == 201

        # Vincular una ficha todavía privada no avisa.
        with Session(engine) as session, session.begin():
            catalogo_publicaciones.vincular(session, corpus, "pub-cronograma", "pub-correccion")
        assert cliente.get("/api/v1/avisos", headers=seguidor).json()["total"] == 0

        # Hacerla pública registra la relación pendiente; repetir el registro no duplica.
        for _ in range(2):
            with Session(engine) as session, session.begin():
                registrar(session, "pub-correccion", "fe-erratas", "Fe de erratas", True)
        historial = cliente.get("/api/v1/avisos", headers=seguidor).json()
        assert_schema(historial, "ListadoAvisos")
        assert (historial["total"], historial["pendientes"]) == (1, 1)
        (aviso,) = historial["items"]
        assert (aviso["motivo"], aviso["relacionada_con"], aviso["publicacion"]["id"]) == (
            "publicacion_relacionada",
            "pub-cronograma",
            "pub-correccion",
        )
        assert aviso["version"] == errata

        # Retirarla y volver a publicarla no repite el aviso.
        for publica in (False, True):
            with Session(engine) as session, session.begin():
                registrar(session, "pub-correccion", "fe-erratas", "Fe de erratas", publica)
        assert cliente.get("/api/v1/avisos", headers=seguidor).json()["total"] == 1

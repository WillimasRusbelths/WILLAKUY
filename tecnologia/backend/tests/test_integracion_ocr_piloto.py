import asyncio
import json
import os
import subprocess
import sys
from datetime import date
from hashlib import sha256
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from willakuy_backend import catalogo_publicaciones, plazas
from willakuy_backend.api import create_app
from willakuy_backend.config import Settings
from willakuy_backend.importador import importar_csv
from willakuy_rag.recuperacion_sql import RecuperadorSql

from tecnologia.infra.testing import temporary_databases

BACKEND = Path(__file__).resolve().parents[1]
TESTS_RAG = BACKEND.parent / "rag/tests"
PDFS = TESTS_RAG / "fixtures/piloto-nube-12"
OCR = TESTS_RAG / "evaluation/piloto_nube_12/ocr_henry/extraccion.json"
CASOS = OCR.parents[1] / "casos.json"
CORPUS = "pn12-ocr-revisado"
RUTA_BUSQUEDA = "/api/v1/documentos/buscar"


def cargar_json(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


@pytest.fixture
def entorno_sql(monkeypatch):
    with temporary_databases("ocr_piloto") as urls:
        url = urls["ocr_piloto"]
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=BACKEND,
            env=os.environ | {"DATABASE_URL": url},
            check=True,
        )
        monkeypatch.setenv("DATABASE_URL", url)
        monkeypatch.setenv("RAG_CORPUS", CORPUS)
        factory = "willakuy_rag.recuperacion_sql:crear_retriever"
        app = create_app(Settings(url, rag_factory=factory, rag_corpus=CORPUS))
        app.dependency_overrides[plazas.hoy_lima] = lambda: date(2030, 1, 15)
        engine = create_engine(url)
        try:
            with TestClient(app) as cliente:
                yield cliente, engine, RecuperadorSql(url, CORPUS)
        finally:
            engine.dispose()


async def incorporar(recuperador, documento, extraccion):
    pdf = (PDFS / documento["archivo"]).read_bytes()
    assert sha256(pdf).hexdigest() == documento["sha256"] == extraccion["version"]
    assert extraccion["archivo"] == documento["archivo"]
    assert extraccion["fuente_url"] == documento["fuente_url"]
    paginas = extraccion["paginas"]
    assert [p["pagina"] for p in paginas] == list(range(1, documento["paginas"] + 1))
    assert all(p["requiere_revision"] is True for p in paginas)

    async def texto_revisable(bytes_pdf):
        assert bytes_pdf == pdf
        return [{k: p[k] for k in ("pagina", "texto", "requiere_revision")} for p in paginas]

    async def no_reextraer(_):
        pytest.fail("Un hash procesado debe reutilizarse sin volver a extraer.")

    opciones = {
        "documento_id": documento["documento_id"],
        "titulo": documento["titulo"],
        "fuente_url": documento["fuente_url"],
        "numero": documento["titulo"].split()[-1],
    }
    resultado = await recuperador.incorporar(pdf, extraer_paginas=texto_revisable, **opciones)
    assert resultado == {
        "documento_id": documento["documento_id"],
        "version": documento["sha256"],
        "paginas": documento["paginas"],
        "estado": "extraida",
        "reutilizada": False,
    }
    repetido = await recuperador.incorporar(pdf, extraer_paginas=no_reextraer, **opciones)
    assert repetido == resultado | {"reutilizada": True}


def buscar(cliente, pregunta):
    respuesta = cliente.get(RUTA_BUSQUEDA, params={"q": pregunta})
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()["resultados"]


def evidencia(cliente, pregunta, documento, pagina, pasaje):
    resultados = buscar(cliente, pregunta)
    esperado = (documento["documento_id"], documento["sha256"], pagina, documento["fuente_url"])
    for fila in resultados:
        identidad = tuple(fila[k] for k in ("documento_id", "version", "pagina", "fuente_url"))
        if identidad == esperado:
            assert pasaje in " ".join(fila["texto"].split())
            return
    pytest.fail(f"No se recuperó {esperado[0]} p. {pagina} para {pregunta!r}")


def comprobar_matriz(cliente, documentos, fase, subtests):
    casos = cargar_json(CASOS)["casos"]
    for caso in casos:
        if caso["fase"] != fase:
            continue
        with subtests.test(caso=caso["id"], fase=fase):
            if caso["debe_abstenerse"]:
                respuesta = cliente.post(
                    "/api/v1/documentos/responder", json={"consulta": caso["consulta"]}
                )
                cuerpo = respuesta.json()
                # Sin Groq, un distractor puede dar 503 con fuentes. La abstención del
                # generador con esos distractores se verifica en el ensayo de proveedor.
                if respuesta.status_code == 503:
                    assert cuerpo["fuentes"] and "afirmaciones" not in cuerpo
                else:
                    assert respuesta.status_code == 200
                    assert cuerpo["estado"] == "sin_evidencia" and cuerpo["afirmaciones"] == []
                continue
            resultados = buscar(cliente, caso["consulta"])
            for evidencia_esperada in caso["evidencias"]:
                doc_id = evidencia_esperada["documento_id"]
                documento = documentos[doc_id]
                pagina = evidencia_esperada["pagina"]
                pasaje = evidencia_esperada["pasaje"].replace(" | ", " ")
                assert any(
                    fila["documento_id"] == doc_id
                    and fila["pagina"] == pagina
                    and fila["version"] == documento["sha256"]
                    and fila["fuente_url"] == documento["fuente_url"]
                    and pasaje in " ".join(fila["texto"].split())
                    for fila in resultados
                ), f"{doc_id} p. {pagina} ausente; recuperado: " + ", ".join(
                    f"{fila['documento_id']} p. {fila['pagina']}" for fila in resultados
                )


@pytest.mark.postgres
def test_ocr_de_escaneos_revision_busqueda_y_fe_de_erratas(entorno_sql, subtests):
    cliente, engine, recuperador = entorno_sql
    inventario = cargar_json(PDFS / "inventario.json")
    assert inventario["sintetico"] is True
    documentos = {doc["documento_id"]: doc for doc in inventario["documentos"]}
    ocr = {doc["documento_id"]: doc for doc in cargar_json(OCR)["documentos"]}
    assert (
        set(documentos)
        == set(ocr)
        == {
            "pn12-cronograma",
            "pn12-resolucion",
            "pn12-plazas",
            "pn12-fe-erratas",
        }
    )
    cronograma, resolucion, cuadro, errata = (
        documentos[f"pn12-{nombre}"]
        for nombre in ("cronograma", "resolucion", "plazas", "fe-erratas")
    )
    for doc in documentos.values():
        asyncio.run(incorporar(recuperador, doc, ocr[doc["documento_id"]]))
    assert buscar(cliente, "adjudicación") == []

    with Session(engine) as db:
        importar_csv(db, TESTS_RAG / "fixtures/plazas-sinteticas.csv")
    with Session(engine) as db, db.begin():
        for doc in documentos.values():
            doc_id = doc["documento_id"]
            catalogo_publicaciones.registrar_publicacion(
                db,
                CORPUS,
                doc_id,
                doc_id,
                tipo=doc["tipo"],
                fecha_publicacion=date(2027, 1, 2 if doc is errata else 1),
                publica=True,
            )
        catalogo_publicaciones.vincular(
            db,
            CORPUS,
            errata["corrige_documento_id"],
            errata["documento_id"],
        )
    assert cliente.get("/api/v1/salud").status_code == 200
    assert cliente.get("/api/v1/documentos/disponibilidad").status_code == 200
    assert cliente.get("/api/v1/plazas").json()["total"] == 2

    for doc in (cronograma, resolucion, cuadro):
        asyncio.run(recuperador.publicar(doc["documento_id"], doc["sha256"], [1]))
    assert not any(f["pagina"] == 2 for f in buscar(cliente, "DEMO-2027-014"))
    for doc in (cronograma, resolucion, cuadro):
        asyncio.run(recuperador.publicar(doc["documento_id"], doc["sha256"], [1, 2]))

    comprobar_matriz(cliente, documentos, "base", subtests)
    evidencia(cliente, "¿Cuándo es la adjudicación?", cronograma, 2, "15 de enero de 2027")
    evidencia(cliente, "¿Qué papeles debo llevar?", resolucion, 2, "copia simple del diploma")
    evidencia(cliente, "DEMO-2027-014", resolucion, 1, "Aprobar las bases")
    for codigo, pagina, celdas in (
        ("PLZ-DEMO-101", 1, "Centro de Prueba Norte UGEL-DEMO-A Matemática 20"),
        ("PLZ-DEMO-102", 1, "Centro de Prueba Sur UGEL-DEMO-A Comunicación 30"),
        ("PLZ-DEMO-103", 2, "Centro de Prueba Este UGEL-DEMO-B Ciencia y Tecnología 24"),
        ("PLZ-DEMO-104", 2, "Centro de Prueba Oeste UGEL-DEMO-B Educación Física 18"),
    ):
        evidencia(cliente, codigo, cuadro, pagina, f"{codigo} {celdas}")
    ficha = f"/api/v1/publicaciones/{cronograma['documento_id']}"
    assert cliente.get(ficha).json()["relacionadas"] == []
    instalacion = cliente.post("/api/v1/instalaciones", json={"transporte": "cabecera"})
    assert instalacion.status_code == 201
    cabeceras = {"Authorization": "Bearer " + instalacion.json()["credencial"]}
    seguimiento = f"/api/v1/seguimientos/convocatoria/{cronograma['documento_id']}"
    assert cliente.put(seguimiento, headers=cabeceras).status_code == 201
    assert cliente.put(seguimiento, headers=cabeceras).status_code == 200
    assert cliente.get("/api/v1/avisos", headers=cabeceras).json()["items"] == []

    asyncio.run(recuperador.publicar(errata["documento_id"], errata["sha256"], [1]))
    asyncio.run(recuperador.publicar(errata["documento_id"], errata["sha256"], [1]))
    comprobar_matriz(cliente, documentos, "correccion", subtests)
    evidencia(
        cliente,
        "¿Cuándo es ahora la adjudicación?",
        errata,
        1,
        "Debe decir: Adjudicación: 18 de enero de 2027.",
    )
    evidencia(
        cliente,
        "¿Cuándo es ahora la adjudicación?",
        cronograma,
        2,
        "Adjudicación: 15 de enero de 2027.",
    )
    evidencia(
        cliente,
        "¿Cuándo termina la inscripción?",
        cronograma,
        1,
        "04 al 08 de enero de 2027",
    )
    respaldo = cliente.post(
        "/api/v1/documentos/responder", json={"consulta": "¿Cuándo es ahora la adjudicación?"}
    )
    assert respaldo.status_code == 503, respaldo.text
    assert any(
        fuente["documento_id"] == errata["documento_id"]
        and fuente["version"] == errata["sha256"]
        and fuente["pagina"] == 1
        and fuente["fuente_url"] == errata["fuente_url"]
        and "18 de enero de 2027" in fuente["texto"]
        for fuente in respaldo.json()["fuentes"]
    )
    sin_evidencia = cliente.post(
        "/api/v1/documentos/responder", json={"consulta": "qzxsincoincidencias"}
    )
    assert sin_evidencia.status_code == 200
    assert sin_evidencia.json()["estado"] == "sin_evidencia"
    assert sin_evidencia.json()["fuentes"] == []
    assert cliente.get(ficha).json()["relacionadas"][0]["fuente_url"] == errata["fuente_url"]
    avisos = cliente.get("/api/v1/avisos", headers=cabeceras).json()["items"]
    assert [aviso["publicacion"]["id"] for aviso in avisos] == [errata["documento_id"]]
    filtro = cliente.get("/api/v1/publicaciones", params={"tipo": "fe_erratas", "anio": 2027})
    assert [item["id"] for item in filtro.json()["items"]] == [errata["documento_id"]]
    with engine.connect() as conexion:
        assert conexion.scalar(text("SELECT count(*) FROM documento_sql_version")) == 4
        assert (
            conexion.scalar(text("SELECT count(*) FROM documento_sql_pagina WHERE revisada")) == 7
        )

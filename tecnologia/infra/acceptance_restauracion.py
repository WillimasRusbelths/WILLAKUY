"""Acepta el Sprint 6 con respaldo, API, PostgreSQL, E5 y Flutter reales."""

import argparse
import asyncio
import json
import os
import sys
import time
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright
from sqlalchemy import create_engine, text

from tecnologia.backend.tests.verificacion_restauracion import (
    comparar_plaza_restaurada,
    verificar_esquema_restaurado,
)
from tecnologia.infra import respaldo
from tecnologia.infra.acceptance import esperar_documental, run, server
from tecnologia.infra.acceptance_corpus_flutter import API, BUILD, WEB
from tecnologia.infra.acceptance_restauracion_flutter import PLAZAS, verificar_flutter
from tecnologia.infra.testing import temporary_databases
from tecnologia.rag.tests.evaluar_corpus_s5 import AUXILIAR, PRINCIPAL, cargar_casos, ingerir
from tecnologia.rag.tests.evaluation.restauracion import evaluar_restauracion


def preparar_origen(entorno, inventarios):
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
    plazas = run(
        [
            sys.executable,
            "-m",
            "willakuy_backend.importador",
            "tecnologia/rag/tests/fixtures/plazas-sinteticas.csv",
        ],
        entorno,
        expected=1,
    )
    assert json.loads(plazas)["aceptadas"] == 4
    ingestas = []
    for lote, corpus, total in (
        ("auxiliar", AUXILIAR, 1),
        ("base", PRINCIPAL, 2),
        ("revision", PRINCIPAL, 1),
    ):
        resultado = ingerir(inventarios[lote], corpus, entorno)
        assert len(resultado["procesados"]) == total and not resultado["pendientes"]
        ingestas.append(resultado)
    return ingestas


def comprobar_rechazos(urls, archivo, huella, inventario):
    invalido = archivo.with_name("invalido.dump")
    invalido.write_bytes(b"Respaldo sintetico invalido")
    try:
        respaldo.restaurar(invalido, urls["invalido"], origen=urls["origen"])
    except respaldo.RespaldoError as error:
        assert "no es un respaldo pg_dump" in str(error)
    else:
        raise AssertionError("Se aceptó un respaldo inválido.")
    assert respaldo.destino_vacio(urls["invalido"])

    engine = create_engine(urls["ocupado"])
    try:
        with engine.begin() as conexion:
            conexion.execute(text("CREATE TABLE previo (id integer PRIMARY KEY)"))
            conexion.execute(text("INSERT INTO previo VALUES (1)"))
        try:
            respaldo.restaurar(archivo, urls["ocupado"], origen=urls["origen"], sha256=huella)
        except respaldo.RespaldoError as error:
            assert "no está vacío" in str(error)
        else:
            raise AssertionError("Se aceptó un destino ocupado.")
        with engine.connect() as conexion:
            assert conexion.scalars(text("SELECT id FROM previo")).all() == [1]
    finally:
        engine.dispose()
    assert respaldo.inventario_tablas(urls["ocupado"]) == {"public.previo": 1}
    assert respaldo.inventario_tablas(urls["origen"]) == inventario
    return {"respaldo_invalido": True, "destino_ocupado": True, "origen_conservado": True}


def comprobar_incompatibilidad(url, pgvector):
    engine = create_engine(url)
    try:
        with engine.connect() as conexion:
            conexion.execute(text("UPDATE alembic_version SET version_num = 's6_incompatible'"))
            try:
                verificar_esquema_restaurado(conexion, pgvector_esperado=pgvector)
            except ValueError as error:
                assert "Alembic" in str(error)
            else:
                raise AssertionError("Se aceptó una revisión incompatible.")
            conexion.rollback()
            return verificar_esquema_restaurado(conexion, pgvector_esperado=pgvector)
    finally:
        engine.dispose()


def comprobar_web(entorno, salida, plaza, caso, documentos):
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
        server(web, entorno, WEB, salida / "flutter.log"),
        server(api, entorno, API + "/api/v1/salud", salida / "api.log") as proceso,
        sync_playwright() as playwright,
    ):
        esperar_documental(proceso, API, 120)
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 1200})
        try:
            resultado = verificar_flutter(
                page, salida, plaza=plaza, caso=caso, documentos=documentos
            )
            return {"chromium": browser.version, **resultado}
        finally:
            browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(".artifacts/s6/integracion"))
    args = parser.parse_args()
    if not (BUILD / "index.html").is_file():
        parser.error(f"Compile Flutter web con API_BASE_URL={API}.")
    manifiesto = os.environ.get("RAG_MODEL_MANIFEST")
    if not manifiesto:
        parser.error("Configure RAG_MODEL_MANIFEST con E5 verificado.")

    salida = args.output.resolve()
    salida.mkdir(parents=True, exist_ok=False)
    entorno = os.environ | {
        "RAG_CORPUS": PRINCIPAL,
        "WILLAKUY_CORS_ORIGINS": WEB,
        "WILLAKUY_RAG_FACTORY": "willakuy_rag.retrieval:crear_retriever",
    }
    reporte = {
        "commit": run(["git", "rev-parse", "HEAD"], entorno).strip(),
        "flutter": json.loads(run(["flutter", "--version", "--machine"], entorno))[
            "frameworkVersion"
        ],
        "apto": False,
    }
    datos, inventarios, documentos = cargar_casos()
    caso = next(caso for caso in datos["casos"] if caso["id"] == "S5-03")
    plazas = json.loads(PLAZAS.read_text(encoding="utf-8"))["plazas"]
    plaza = next(fila for fila in plazas if fila["id"] == "demo-001")
    del plaza["publica"]
    try:
        with (
            temporary_databases("origen", "destino", "ocupado", "invalido") as urls,
            TemporaryDirectory(prefix="willakuy-s6-") as temporal,
        ):
            origen, destino = urls["origen"], urls["destino"]
            archivo = Path(temporal) / "origen.dump"
            reporte["ingestas"] = preparar_origen(entorno | {"DATABASE_URL": origen}, inventarios)
            inventario = respaldo.inventario_tablas(origen)
            inicio = time.perf_counter()
            copia = respaldo.respaldar(origen, archivo)
            intermedio = time.perf_counter()
            restaurada = respaldo.restaurar(archivo, destino, origen=origen, sha256=copia["sha256"])
            fin = time.perf_counter()
            campos = ("postgresql", "pgvector", "alembic", "sha256")
            assert all(copia[campo] == restaurada[campo] for campo in campos)
            assert respaldo.inventario_tablas(destino) == inventario
            reporte["respaldo"] = {campo: copia[campo] for campo in (*campos, "bytes")}
            reporte["segundos"] = {
                "respaldo": round(intermedio - inicio, 3),
                "restauracion": round(fin - intermedio, 3),
            }
            reporte["rechazos"] = comprobar_rechazos(urls, archivo, copia["sha256"], inventario)
            reporte["esquema_tras_rechazar_alembic_incompatible"] = comprobar_incompatibilidad(
                destino, copia["pgvector"]
            )
            reporte["api"] = comparar_plaza_restaurada(
                origen, destino, plaza_esperada=plaza, hoy=date(2030, 1, 15)
            )
            reporte["documentos"] = asyncio.run(
                evaluar_restauracion(origen, destino, Path(manifiesto))
            )
            assert reporte["documentos"]["apto"]
            assert {fila["caso"] for fila in reporte["documentos"]["casos"]} == {
                "S5-03",
                "S5-04",
                "S5-05",
            }
            reporte["navegador"] = comprobar_web(
                entorno | {"DATABASE_URL": destino}, salida, plaza, caso, documentos
            )
        reporte["apto"] = True
    finally:
        (salida / "resultado.json").write_text(
            json.dumps(reporte, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    main()

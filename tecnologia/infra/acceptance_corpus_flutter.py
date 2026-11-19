"""Acepta el lote de S5 con Flutter, API, PostgreSQL y E5 reales."""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

from tecnologia.infra.acceptance import esperar_documental, run, server
from tecnologia.infra.testing import ROOT, temporary_databases
from tecnologia.rag.tests.evaluar_corpus_s5 import (
    AUXILIAR,
    PRINCIPAL,
    cargar_casos,
    contrastar,
    ingerir,
)

API = "http://127.0.0.1:8000"
WEB = "http://127.0.0.1:8080"
BUILD = ROOT / "tecnologia/app/build/web"


def buscar(page, consulta, *, web_url=WEB, api_url=API):
    ruta = api_url + "/api/v1/documentos/buscar"
    page.goto(web_url, wait_until="networkidle")
    page.locator("flt-semantics-placeholder").evaluate("element => element.click()")
    page.get_by_role("tab", name=re.compile("Documentos")).click()
    campo = page.get_by_role("textbox", name=re.compile("Consulta documental"))
    campo.click()
    expect(campo).to_have_attribute("autocorrect", "on")
    expect(campo).to_be_focused()
    page.keyboard.insert_text(consulta)
    expect(campo).to_have_value(consulta)
    with page.expect_response(
        lambda response: (
            response.url.startswith(ruta + "?")
            and parse_qs(urlsplit(response.url).query).get("q") == [consulta]
        )
    ) as captura:
        page.get_by_role("button", name="Buscar evidencia").click()
    response = captura.value
    assert response.status == 200, f"La búsqueda devolvió HTTP {response.status}."
    return response.json()["resultados"]


def esperar_texto(page, texto):
    coincidencia = page.get_by_text(texto, exact=False).or_(page.get_by_label(texto, exact=False))
    expect(coincidencia.first).to_be_visible()


def verificar_fuente(page, caso, documentos, salida, *, web_url=WEB, api_url=API):
    fragmentos = buscar(page, caso["consulta"], web_url=web_url, api_url=api_url)
    resultado = contrastar(caso, documentos, fragmentos)
    assert resultado["aprobado"], f"Falló el contraste de {caso['id']}."
    indice = resultado["posicion_esperada"] - 1
    fragmento = fragmentos[indice]
    esperar_texto(page, caso["esperado"]["pasaje"])
    esperar_texto(page, f"Documento ID {fragmento['documento_id']}")
    esperar_texto(page, f"Versión {fragmento['version']}")
    esperar_texto(page, f"Página {fragmento['pagina']}")
    fuente = fragmento["fuente_url"]
    esperar_texto(page, fuente)

    enlace = page.get_by_role("button", name="Abrir fuente", exact=True).nth(indice)
    fuente_abierta = abrir_fuente_sintetica(page, enlace, fuente)
    page.screenshot(path=str(salida / f"{caso['id']}.png"), full_page=True)
    return resultado | {"fuente_abierta": fuente_abierta}


def abrir_fuente_sintetica(page, enlace, fuente):
    # Capturar la navegación del popup sin depender de una fuente externa de prueba.
    page.context.route(
        "https://example.org/**", lambda route: route.fulfill(body="Fuente sintética")
    )
    try:
        with page.context.expect_event(
            "request",
            predicate=lambda request: request.is_navigation_request() and request.url == fuente,
        ) as solicitud:
            with page.context.expect_page() as popup:
                enlace.click()
        popup.value.close()
    finally:
        page.context.unroute("https://example.org/**")
    return solicitud.value.url


def verificar_corpus(page, corpus, entorno, casos, inventarios, documentos, salida, reporte):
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
    with server(
        api,
        entorno | {"RAG_CORPUS": corpus},
        API + "/api/v1/salud",
        salida / f"{corpus}.log",
    ) as proceso:
        esperar_documental(proceso, API, 120)
        if corpus == PRINCIPAL:
            assert buscar(page, casos[0]["consulta"]) == []
            esperar_texto(page, "No hay evidencia disponible para esta consulta.")
            reporte["corpus_vacio"] = True

        for fase in ("base", "revision"):
            if corpus == PRINCIPAL:
                ingesta = ingerir(inventarios[fase], corpus, entorno)
                assert len(ingesta["procesados"]) == (2 if fase == "base" else 1)
                assert not ingesta["pendientes"]
                reporte["ingestas"].append(ingesta)
            for caso in casos:
                if caso["corpus"] == corpus and caso["fase"] == fase:
                    reporte["casos"].append(verificar_fuente(page, caso, documentos, salida))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(".artifacts/s5/corpus-flutter"))
    args = parser.parse_args()
    if not (BUILD / "index.html").is_file():
        parser.error(f"Compile Flutter web con API_BASE_URL={API}.")
    if not os.environ.get("RAG_MODEL_MANIFEST"):
        parser.error("Configure RAG_MODEL_MANIFEST con el modelo E5 verificado.")

    salida = args.output.resolve()
    salida.mkdir(parents=True, exist_ok=True)
    datos, inventarios, documentos = cargar_casos()
    entorno = os.environ | {
        "WILLAKUY_CORS_ORIGINS": WEB,
        "WILLAKUY_RAG_FACTORY": "willakuy_rag.retrieval:crear_retriever",
    }
    manifiesto = json.loads(Path(entorno["RAG_MODEL_MANIFEST"]).read_text(encoding="utf-8"))
    reporte = {
        "commit": run(["git", "rev-parse", "HEAD"], entorno).strip(),
        "modelo": manifiesto["model_id"],
        "revision_e5": manifiesto["revision"],
        "corpus_vacio": False,
        "ingestas": [],
        "casos": [],
        "apto": False,
    }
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
    try:
        with temporary_databases("corpus") as urls:
            entorno["DATABASE_URL"] = urls["corpus"]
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
            ingesta = ingerir(inventarios["auxiliar"], AUXILIAR, entorno)
            assert len(ingesta["procesados"]) == 1 and not ingesta["pendientes"]
            reporte["ingestas"].append(ingesta)
            with (
                server(web, entorno, WEB, salida / "flutter.log"),
                sync_playwright() as playwright,
            ):
                browser = playwright.chromium.launch()
                page = browser.new_page(viewport={"width": 1440, "height": 1200})
                try:
                    for corpus in (PRINCIPAL, AUXILIAR):
                        verificar_corpus(
                            page,
                            corpus,
                            entorno,
                            datos["casos"],
                            inventarios,
                            documentos,
                            salida,
                            reporte,
                        )
                except Exception:
                    (salida / "navegador.html").write_text(page.content(), encoding="utf-8")
                    raise
                finally:
                    browser.close()
        assert len(reporte["casos"]) == len(datos["casos"]) > 0
        reporte["apto"] = True
    finally:
        (salida / "resultado.json").write_text(
            json.dumps(reporte, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    main()

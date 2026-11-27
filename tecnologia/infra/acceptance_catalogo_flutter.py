"""Aceptación 2.2 con Flutter, API de Juanjo #70 y PostgreSQL reales; sin OCR/LLM."""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import httpx
from playwright.sync_api import expect, sync_playwright
from sqlalchemy import create_engine, text

from tecnologia.infra.acceptance import completar_consulta, esperar_documental, server
from tecnologia.infra.acceptance_corpus_flutter import abrir_fuente_sintetica, esperar_texto
from tecnologia.infra.testing import ROOT, database_unavailable, temporary_databases

BACKEND_COMMIT = "1d5f07b0f1412f116cff827679af45666bf49375"
API = "http://127.0.0.1:8000"
WEB = "http://127.0.0.1:8080"
CORPUS = "williams-catalogo-22"


def sembrar(url):
    engine = create_engine(url)
    try:
        with engine.begin() as conn:
            for i in range(23):
                doc, publicacion = f"doc-demo-{i:02}", f"pub-{i:02}"
                versiones = (
                    [("a" * 64, False), ("b" * 64, True)] if i == 0 else [(f"{i:064x}", True)]
                )
                for version, activa in versiones:
                    params = {
                        "corpus": CORPUS,
                        "doc": doc,
                        "version": version,
                        "activa": activa,
                        "titulo": "Cronograma DEMO-CAT"
                        if i == 0
                        else (
                            "Fe de erratas DEMO-CAT" if i == 21 else f"Publicación SINTÉTICA {i:02}"
                        ),
                        "fuente": f"https://example.org/fixtures/{doc}-{version[:2]}.pdf",
                        "numero": "democat" if i == 0 else f"demo{i:02}",
                        "texto": "Adjudicación DEMO-CAT: 18 de enero de 2027."
                        if i == 0
                        else "Contenido sintético de evaluación del catálogo.",
                    }
                    conn.execute(
                        text("""
                        INSERT INTO documento_sql_version
                        (corpus,documento_id,version,titulo,fuente_url,numero_normalizado,
                         paginas,estado,activo)
                        VALUES (:corpus,:doc,:version,:titulo,:fuente,:numero,1,'extraida',:activa)
                    """),
                        params,
                    )
                    conn.execute(
                        text("""
                        INSERT INTO documento_sql_pagina
                        (corpus,documento_id,version,pagina,texto,requiere_revision,revisada)
                        VALUES (:corpus,:doc,:version,1,:texto,false,true)
                    """),
                        params,
                    )
                conn.execute(
                    text("""
                    INSERT INTO catalogo_publicacion
                    (corpus,id,documento_id,tipo,fecha_publicacion,ugel,publica)
                    VALUES (:corpus,:id,:doc,:tipo,DATE '2027-01-04',:ugel,:publica)
                """),
                    {
                        "corpus": CORPUS,
                        "id": publicacion,
                        "doc": doc,
                        "tipo": "Fe de erratas" if i == 21 else "Convocatoria",
                        "ugel": "UGEL-DEMO-A" if i == 0 else None,
                        "publica": i != 22,
                    },
                )
            conn.execute(
                text("""
                INSERT INTO catalogo_relacion(corpus,publicacion_a,publicacion_b)
                VALUES (:corpus,'pub-00','pub-21')
            """),
                {"corpus": CORPUS},
            )
    finally:
        engine.dispose()


def escribir(page, value):
    campo = page.get_by_role("textbox", name=re.compile(r"^Buscar publicaciones(?:\s|$)"))
    campo.click()
    expect(campo).to_have_attribute("autocorrect", "on")
    expect(campo).to_be_focused()
    campo.press("ControlOrMeta+A")
    page.keyboard.insert_text(value)
    expect(campo).to_have_value(value)


def bajar_hasta(page, locator):
    # Flutter expone un proxy de scroll nativo al activar accesibilidad web.
    # Desplazar ese proxy produce el evento de scroll que consume el motor.
    scroll = page.locator("flt-semantics:has(> flt-semantics-scroll-overflow)")
    expect(scroll.first).to_be_attached()
    for _ in range(16):
        if locator.count() and locator.is_visible():
            return
        scroll.evaluate_all("(nodes) => nodes.forEach(el => el.scrollBy(0, 700))")
        page.wait_for_timeout(200)
    expect(locator).to_be_visible()


def aplicar(page, q):
    with page.expect_response(
        lambda r: (
            "/api/v1/publicaciones?" in r.url
            and r.request.method == "GET"
            and r.status == 200
            and httpx.URL(r.url).params.get("q") == q
        )
    ) as response:
        page.get_by_role("button", name="Aplicar filtros", exact=True).click()
    return response.value.json()


def navegador(page, salida, url):
    page.goto(WEB, wait_until="networkidle")
    page.locator("flt-semantics-placeholder").evaluate("element => element.click()")
    esperar_texto(page, "Publicaciones recientes")
    esperar_texto(page, "Cronograma DEMO-CAT")
    page.get_by_role("button", name="Explorar", exact=True).click()
    esperar_texto(page, "22 publicaciones encontradas")
    page.get_by_role("button", name=re.compile("Todos los tipos")).click()
    page.get_by_label("Convocatoria", exact=True).last.click()
    page.get_by_role("button", name=re.compile("Todos los años")).click()
    page.get_by_label("2027", exact=True).last.click()
    page.get_by_role("button", name=re.compile("Todas las UGEL")).click()
    page.get_by_label("UGEL-DEMO-A", exact=True).last.click()
    escribir(page, "DEMO-CAT")
    data = aplicar(page, "DEMO-CAT")
    assert [p["id"] for p in data["items"]] == ["pub-00"]
    assert data["tamano"] == 20
    esperar_texto(page, "1 publicaciones encontradas")
    page.screenshot(path=str(salida / "explorar.png"), full_page=True)
    page.get_by_role("button", name="Ver publicación", exact=True).click()
    esperar_texto(page, "Publicaciones relacionadas")
    abrir_fuente_sintetica(
        page,
        page.get_by_role("button", name="Abrir fuente de la publicación"),
        "https://example.org/fixtures/doc-demo-00-bb.pdf",
    )
    esperar_texto(page, "Fe de erratas DEMO-CAT")
    page.get_by_text("Fe de erratas DEMO-CAT", exact=False).or_(
        page.get_by_label("Fe de erratas DEMO-CAT", exact=False)
    ).first.click()
    esperar_texto(page, "Cronograma DEMO-CAT")
    page.screenshot(path=str(salida / "relacionadas.png"), full_page=True)
    for _ in range(2):
        page.get_by_role("button", name=re.compile("Atrás|Back")).click()
    esperar_texto(page, "Explora las publicaciones.")
    escribir(page, "consulta-sin-coincidencia-zzzz")
    assert aplicar(page, "consulta-sin-coincidencia-zzzz")["items"] == []
    esperar_texto(page, "No encontramos publicaciones con estos filtros.")
    escribir(page, "DEMO-CAT")
    with database_unavailable(url):
        with page.expect_response(lambda r: "/api/v1/publicaciones?" in r.url) as fallo:
            page.get_by_role("button", name="Aplicar filtros", exact=True).click()
        assert fallo.value.status == 503
        esperar_texto(page, "El catálogo no está disponible.")
    escribir(page, "borrador-que-no-debe-enviarse")
    with page.expect_response(lambda r: "/api/v1/publicaciones?" in r.url) as retry:
        page.get_by_role("button", name="Reintentar", exact=True).click()
    assert retry.value.status == 200
    assert httpx.URL(retry.value.url).params["q"] == "DEMO-CAT"
    page.get_by_role("button", name="Limpiar filtros", exact=True).click()
    esperar_texto(page, "22 publicaciones encontradas")
    siguiente = page.get_by_role("button", name="Siguiente", exact=True)
    bajar_hasta(page, siguiente)
    with page.expect_response(
        lambda r: "/api/v1/publicaciones?" in r.url and httpx.URL(r.url).params.get("pagina") == "2"
    ) as dos:
        siguiente.click()
    assert len(dos.value.json()["items"]) == 2
    esperar_texto(page, "Página 2")
    page.get_by_role("button", name="Consultar", exact=True).click()
    completar_consulta(page, "DEMO-CAT")
    with page.expect_response(lambda r: r.url.endswith("/documentos/responder")) as respuesta:
        page.get_by_role("button", name="Responder", exact=True).click()
    assert respuesta.value.status == 503
    assert respuesta.value.json()["fuentes"][0]["version"] == "b" * 64
    esperar_texto(page, "Evidencia recuperada")
    page.get_by_role("button", name="Ver publicación", exact=True).click()
    esperar_texto(page, "Fuente de la consulta · Página 1")
    esperar_texto(page, "Publicaciones relacionadas")
    abrir_fuente_sintetica(
        page,
        page.get_by_role("button", name="Abrir PDF citado"),
        "https://example.org/fixtures/doc-demo-00-bb.pdf",
    )
    page.screenshot(path=str(salida / "desde-cita.png"), full_page=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path(".artifacts/catalogo-2-2"))
    args = parser.parse_args()
    backend, salida = args.backend.resolve(), args.output.resolve()
    salida.mkdir(parents=True, exist_ok=True)
    commit = subprocess.check_output(
        ["git", "-C", str(backend), "rev-parse", "HEAD"], text=True
    ).strip()
    assert commit == BACKEND_COMMIT, "La aceptación requiere el commit revisado de Juanjo."
    reporte = {
        "backend_commit": commit,
        "cliente_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "apto": False,
        "alcance": "API/PostgreSQL/Flutter reales; fuentes sintéticas, sin OCR/LLM remoto",
    }
    try:
        with temporary_databases("catalogo22") as urls:
            url = urls["catalogo22"]
            env = os.environ | {
                "DATABASE_URL": url,
                "RAG_CORPUS": CORPUS,
                "WILLAKUY_CORS_ORIGINS": WEB,
                "WILLAKUY_LLM_ENABLED": "false",
                "WILLAKUY_RAG_FACTORY": "willakuy_rag.recuperacion_sql:crear_retriever",
            }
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
                cwd=backend,
                env=env,
                check=True,
            )
            sembrar(url)
            with server(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "willakuy_backend.api:create_app",
                    "--factory",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8000",
                ],
                env,
                API + "/api/v1/salud",
                salida / "api.log",
            ) as api:
                esperar_documental(api, API, 120)
                with httpx.Client(base_url=API, timeout=20) as client:
                    h = client.get(
                        "/api/v1/publicaciones/desde-documento",
                        params={"documento_id": "doc-demo-00", "version": "a" * 64},
                    )
                    assert h.status_code == 200 and h.json()["version"] == "b" * 64
                    assert h.json()["id"] == "pub-00"
                    for id in ("pub-22", "inexistente"):
                        r = client.get("/api/v1/publicaciones/" + id)
                        assert r.status_code == 404 and r.json()["codigo"] == "NO_ENCONTRADO"
                    assert (
                        client.get("/api/v1/publicaciones", params={"q": "x" * 201}).status_code
                        == 422
                    )
                    reporte["historica"] = h.json()
                with (
                    server(
                        [
                            sys.executable,
                            "-m",
                            "http.server",
                            "8080",
                            "--bind",
                            "127.0.0.1",
                            "--directory",
                            str(ROOT / "tecnologia/app/build/web"),
                        ],
                        env,
                        WEB,
                        salida / "web.log",
                    ),
                    sync_playwright() as playwright,
                ):
                    browser = playwright.chromium.launch(headless=True)
                    page = browser.new_page(viewport={"width": 1440, "height": 1200})
                    try:
                        navegador(page, salida, url)
                    except Exception:
                        page.screenshot(path=str(salida / "fallo.png"), full_page=True)
                        (salida / "fallo.html").write_text(page.content())
                        raise
                    finally:
                        browser.close()
                reporte["apto"] = True
                reporte["casos"] = [
                    "recientes",
                    "filtros_AND",
                    "paginacion_20",
                    "ficha_fuente",
                    "relacionadas",
                    "vacio",
                    "DB_503_recuperacion",
                    "retry_original",
                    "cita_a_ficha",
                    "URL_citada",
                    "historica_a_actual",
                    "privado_404",
                    "entrada_422",
                ]
    finally:
        (salida / "resultado.json").write_text(json.dumps(reporte, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

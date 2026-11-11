"""Aceptación S3 en Flutter y la API con PostgreSQL, E5 y Ollama reales."""

import argparse
import asyncio
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from time import monotonic

import httpx
from playwright.sync_api import expect, sync_playwright
from willakuy_rag.llm.ollama import ClienteOllama

from tecnologia.infra.acceptance import esperar_documental, run, server
from tecnologia.infra.testing import ROOT, temporary_databases
from tecnologia.rag.tests.evaluation_respuestas.capturar_ollama import (
    FIXTURES,
    PERFIL,
    _preparar_db,
    capturar,
    load_dataset,
)

API = "http://127.0.0.1:8000"
WEB = "http://127.0.0.1:8080"
OLLAMA = "http://127.0.0.1:11435"
RESPONDER = API + "/api/v1/documentos/responder"


def iniciar_ollama(stack, binario, output, nombre, perfil):
    entorno = os.environ | {"OLLAMA_HOST": "127.0.0.1:11435", "OLLAMA_NO_CLOUD": "1"}
    inicio = monotonic()
    proceso = stack.enter_context(
        server([str(binario), "serve"], entorno, OLLAMA + "/api/version", output / f"{nombre}.log")
    )
    with httpx.Client(base_url=OLLAMA, trust_env=False, timeout=120) as http:
        version = http.get("/api/version").raise_for_status().json()["version"]
        if version != perfil["version_servidor_referencia"]:
            raise ValueError("La versión de Ollama no coincide con el perfil.")
        modelos = http.get("/api/tags").raise_for_status().json()["models"]
        modelo = next((m for m in modelos if m["name"] == perfil["modelo"]), {})
        digest = perfil["digest_manifiesto"].removeprefix("sha256:")
        if modelo.get("digest", "").removeprefix("sha256:") != digest:
            raise ValueError("El digest del modelo no coincide con el perfil.")
        http.post(
            "/api/chat",
            json={
                "model": perfil["modelo"],
                "messages": [],
                "keep_alive": "10m",
                "options": {"num_ctx": perfil["contexto_tokens"]},
            },
        ).raise_for_status()
    # La carga de pesos no procesa el prefijo compartido. Esta consulta de preparación
    # usa datos independientes de la aceptación y no se cuenta como un caso de usuario.
    cliente = ClienteOllama(OLLAMA, perfil["modelo"])
    mensajes = [
        {"role": "system", "content": ""},
        {
            "role": "user",
            "content": json.dumps(
                {
                    "pregunta": "¿De qué color es la ficha de calibración?",
                    "fragmentos": [
                        {"id": "F1", "pagina": 1, "texto": "La ficha de calibración es azul."}
                    ],
                }
            ),
        },
    ]
    with ThreadPoolExecutor(max_workers=1) as executor:
        prueba = executor.submit(asyncio.run, cliente.generar(mensajes)).result()
    if prueba.propuesta["sin_evidencia"]:
        raise RuntimeError("Ollama no respondió a la consulta sintética de preparación.")
    return {"pid": proceso.pid, "preparacion_ms": round((monotonic() - inicio) * 1000, 2)}


def consultar(page, boton, consulta, estado_http, captura, *, escribir=True):
    campo = page.get_by_role("textbox", name="Consulta documental")
    if escribir:
        campo.click()
        expect(campo).to_have_attribute("autocorrect", "on")
        expect(campo).to_be_focused()
        campo.press("ControlOrMeta+a")
        page.keyboard.insert_text(consulta)
    expect(campo).to_have_value(consulta)
    inicio = monotonic()
    with page.expect_response(
        lambda r: r.url == RESPONDER and r.request.method == "POST", timeout=30000
    ) as esperada:
        page.get_by_role("button", name=boton, exact=True).click()
    respuesta = esperada.value
    latencia = round((monotonic() - inicio) * 1000, 2)
    assert respuesta.status == estado_http, (captura, respuesta.status)
    assert respuesta.request.post_data_json["consulta"] == consulta, (captura, consulta)
    return {"http": estado_http, "latencia_ms": latencia, "salida": respuesta.json()}


def esperar_texto_accesible(locator, *frases):
    limite = monotonic() + 10
    while True:
        estado = locator.aria_snapshot()
        if all(frase in estado for frase in frases):
            return
        if monotonic() >= limite:
            raise AssertionError(f"No aparecen {frases} en el árbol accesible:\n{estado}")
        locator.page.wait_for_timeout(100)


def recorrido(page, output, detener, restaurar, dataset):
    eventos = []
    page.on(
        "request",
        lambda req: (
            eventos.append(req.post_data_json)
            if req.url == RESPONDER and req.method == "POST"
            else None
        ),
    )
    page.goto(WEB, wait_until="networkidle")
    page.locator("flt-semantics-placeholder").evaluate("element => element.click()")
    expect(page.get_by_role("button", name="Ver detalle").first).to_be_visible(timeout=30000)
    page.get_by_role("tab", name="Documentos").click()
    page.get_by_role("button", name="Fragmentos").click()
    page.get_by_label("Respuesta con citas", exact=True).last.click()
    positiva, negativa = dataset["casos"][0]["consulta"], dataset["casos"][5]["consulta"]

    correcta = consultar(page, "Responder", positiva, 200, "respuesta")
    assert correcta["salida"]["estado"] == "respondida"
    expect(page.get_by_role("button", name="Ver cita F1")).to_be_visible(timeout=10000)
    page.get_by_role("button", name="Ver cita F1").click()
    dialogo = page.get_by_role("alertdialog")
    esperar_texto_accesible(dialogo, "Página 2", "copia del diploma")
    expect(dialogo.get_by_role("button", name="Abrir fuente")).to_be_visible()
    page.screenshot(path=str(output / "cita.png"), full_page=True)
    page.get_by_role("button", name="Cerrar", exact=True).click()

    abstencion = consultar(page, "Responder", negativa, 200, "abstencion")
    assert abstencion["salida"]["estado"] == "sin_evidencia"
    esperar_texto_accesible(
        page.locator("body"), "No hay evidencia suficiente para responder esta consulta."
    )
    page.screenshot(path=str(output / "abstencion.png"), full_page=True)

    detener()
    fallo = consultar(page, "Responder", positiva, 503, "fallo")
    assert fallo["salida"]["codigo"] == "GENERACION_NO_DISPONIBLE"
    assert fallo["salida"]["fuentes"]
    esperar_texto_accesible(
        page.locator("body"),
        "No se pudo generar la respuesta. Puedes reintentar.",
        "Evidencia recuperada",
    )
    expect(page.get_by_role("button", name="Reintentar", exact=True)).to_be_visible()
    page.screenshot(path=str(output / "ollama-detenido.png"), full_page=True)
    with httpx.Client(base_url=API, trust_env=False, timeout=5) as http:
        plazas = http.get("/api/v1/plazas", params={"ugel": "UGEL-DEMO-A"}).raise_for_status()
        assert [p["id"] for p in plazas.json()["plazas"]] == ["demo-001"]
        buscar = http.get("/api/v1/documentos/buscar", params={"q": positiva}).raise_for_status()
        assert buscar.json()["resultados"]
    segundo = restaurar()
    recuperada = consultar(page, "Reintentar", positiva, 200, "reintento", escribir=False)
    assert recuperada["salida"]["estado"] == "respondida"
    expect(page.get_by_role("button", name="Ver cita F1")).to_be_visible(timeout=10000)
    page.screenshot(path=str(output / "ollama-recuperado.png"), full_page=True)
    assert [evento["consulta"] for evento in eventos] == [positiva, negativa, positiva, positiva]
    return {
        "respuesta": correcta,
        "abstencion": abstencion,
        "ollama_detenido": fallo,
        "ollama_restaurado": segundo,
        "reintento": recuperada,
        "post_observados": eventos,
        "plazas_http_durante_fallo": plazas.status_code,
        "buscar_http_durante_fallo": buscar.status_code,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ollama", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args()
    output = args.salida.resolve()
    web = ROOT / "tecnologia/app/build/web"
    if not (web / "index.html").is_file():
        parser.error("Compile Flutter web con API_BASE_URL=http://127.0.0.1:8000.")
    output.mkdir(parents=True, exist_ok=False)
    perfil = json.loads(PERFIL.read_text())
    dataset, _ = load_dataset()
    iniciar = args.ollama.resolve()

    with ExitStack() as servicios, ExitStack() as proveedor:
        primero = iniciar_ollama(proveedor, iniciar, output, "ollama-inicial", perfil)
        captura = capturar(OLLAMA)
        (output / "el2.json").write_text(json.dumps(captura, ensure_ascii=False, indent=2) + "\n")
        db = servicios.enter_context(temporary_databases("aceptacion_s3"))["aceptacion_s3"]
        entorno = os.environ | {
            "DATABASE_URL": db,
            "RAG_CORPUS": "aceptacion_s3",
            "WILLAKUY_CORS_ORIGINS": WEB,
            "WILLAKUY_RAG_FACTORY": "willakuy_rag.retrieval:crear_retriever",
            "WILLAKUY_LLM_ENABLED": "true",
            "WILLAKUY_LLM_BASE_URL": OLLAMA,
            "WILLAKUY_LLM_MODEL": perfil["modelo"],
        }
        _preparar_db(db, entorno["RAG_CORPUS"], True, dataset)
        seed = run(
            [
                sys.executable,
                "-m",
                "willakuy_backend.importador",
                str(FIXTURES / "plazas-sinteticas.csv"),
            ],
            entorno,
            expected=1,
        )
        assert json.loads(seed)["aceptadas"] == 4
        api = servicios.enter_context(
            server(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "tecnologia.infra.tests.live_api:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8000",
                ],
                entorno,
                API + "/api/v1/salud",
                output / "api.log",
            )
        )
        servicios.enter_context(
            server(
                [
                    sys.executable,
                    "-m",
                    "http.server",
                    "8080",
                    "--bind",
                    "127.0.0.1",
                    "--directory",
                    str(web),
                ],
                entorno,
                WEB,
                output / "web.log",
            )
        )
        disponibilidad = esperar_documental(api, API, 120)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=os.environ.get("CHROMIUM_EXECUTABLE_PATH")
            )
            try:
                page = browser.new_page(viewport={"width": 1280, "height": 1000})
                resultado = recorrido(
                    page,
                    output,
                    proveedor.close,
                    lambda: iniciar_ollama(proveedor, iniciar, output, "ollama-reinicio", perfil),
                    dataset,
                )
            except Exception:
                page.screenshot(path=str(output / "flutter-fallo.png"), full_page=True)
                (output / "flutter-aria.txt").write_text(page.locator("body").aria_snapshot())
                raise
            finally:
                browser.close()
        reporte = {
            "commit": captura["metadatos"]["commit"],
            "arbol_limpio": captura["metadatos"]["arbol_limpio"],
            "perfil": captura["metadatos"]["parametros"],
            "versiones": captura["metadatos"]["versiones"],
            "disponibilidad_documental": disponibilidad,
            "ollama_inicial": primero,
            "escenarios": resultado,
        }
        (output / "i3.json").write_text(json.dumps(reporte, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()

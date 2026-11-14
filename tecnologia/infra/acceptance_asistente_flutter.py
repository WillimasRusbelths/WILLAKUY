"""Aceptacion S4 I2: recorrido Flutter web + API + SQL reales con fallo recuperable."""

import argparse
import contextlib
import importlib.metadata
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import httpx

from tecnologia.infra.acceptance_asistente_plazas import (
    CONSULTAS,
    CSV,
    ROOT,
    RUTA,
    _git,
    comprobar_db_eliminada,
    comprobar_modulos,
    comprobar_ruta,
    comprobar_variable,
    resultado,
    resumir,
)

WEB = ROOT / "tecnologia/app/build/web"
SALIDA_DEFECTO = ROOT / ".artifacts/s4/recorrido"
CODIGO = "C\u00f3digo: DEMO-001"


def comprobar_build(base=WEB):
    if not (base / "index.html").exists():
        detalle = "Compile Flutter web con API_BASE_URL=http://127.0.0.1:8000 primero."
        return resultado("flutter_web_compilado", "bloqueado", detalle)
    return resultado("flutter_web_compilado", "aprobado", "Existe build/web.")


def comprobar_build_con_asistente(base=WEB):
    try:
        contenido = (base / "main.dart.js").read_bytes()
    except OSError:
        contenido = b""
    if b"asistente" in contenido:
        return resultado("build_incluye_asistente", "aprobado", "El build incluye el asistente.")
    detalle = "El build no incluye el asistente; compile con la rama de W2."
    return resultado("build_incluye_asistente", "bloqueado", detalle)


def preflight():
    return [
        comprobar_variable("WILLAKUY_TEST_ADMIN_URL"),
        comprobar_modulos(),
        comprobar_ruta(),
        comprobar_build(),
        comprobar_build_con_asistente(),
    ]


def capturar(page, destino):
    with contextlib.suppress(Exception):
        page.screenshot(path=str(destino), full_page=True)


def paso(nombre, funcion, page, ctx):
    try:
        funcion(page, ctx)
    except Exception as error:
        capturar(page, ctx.salida / (nombre + "-fallo.png"))
        mensaje = (str(error).splitlines() or [""])[0][:200]
        return resultado(nombre, "fallido", type(error).__name__ + ": " + mensaje)
    return resultado(nombre, "aprobado")


def publicas(ctx):
    return [r for r in ctx.respuestas if r.url.endswith(RUTA) and r.request.method == "POST"]


def consulta_de(respuesta):
    return respuesta.request.post_data_json["consulta"]


def consultar(page, texto):
    from playwright.sync_api import expect

    campo = page.get_by_role("textbox", name=re.compile("Consulta de plazas"))
    campo.click()
    expect(campo).to_have_attribute("autocorrect", "on")
    expect(campo).to_be_focused()
    campo.press("ControlOrMeta+a")
    page.keyboard.insert_text(texto)
    expect(campo).to_have_value(texto)
    page.get_by_role("button", name="Consultar plazas").click()
    return campo


def texto(page, mensaje):
    """Texto suelto de Flutter web: puede salir como texto o como etiqueta."""
    por_texto = page.get_by_text(mensaje, exact=False)
    return por_texto.or_(page.get_by_label(mensaje, exact=False)).first


def abrir_asistente(page, ctx):
    from playwright.sync_api import expect

    page.goto(ctx.web_url, wait_until="networkidle")
    page.locator("flt-semantics-placeholder").evaluate("element => element.click()")
    page.get_by_role("tab", name=re.compile("Asistente")).click()
    expect(texto(page, "Asistente de plazas")).to_be_visible(timeout=30000)
    capturar(page, ctx.salida / "asistente-inicio.png")


def paso_resultado(page, ctx):
    from playwright.sync_api import expect

    consultar(page, CONSULTAS["listar"])
    expect(page.get_by_label("Plazas encontradas", exact=False).first).to_be_visible(timeout=30000)
    expect(page.get_by_label("Fuente: SQL", exact=False).first).to_be_visible()
    expect(page.get_by_label(CODIGO, exact=False).first).to_be_visible()
    expect(page.get_by_role("button", name="Abrir fuente").first).to_be_visible()
    ultima = publicas(ctx)[-1]
    assert ultima.status == 200, "La solicitud no respondio 200."
    assert consulta_de(ultima) == CONSULTAS["listar"], "Se envio otra consulta."
    capturar(page, ctx.salida / "asistente-resultado.png")


def paso_vacio(page, ctx):
    from playwright.sync_api import expect

    consultar(page, CONSULTAS["listar_vacio"])
    mensaje = "No hay plazas vigentes para esta consulta."
    expect(texto(page, mensaje)).to_be_visible(timeout=30000)
    assert publicas(ctx)[-1].status == 200, "El vacio no respondio 200."
    capturar(page, ctx.salida / "asistente-vacio.png")


def paso_fuera_de_alcance(page, ctx):
    from playwright.sync_api import expect

    consultar(page, CONSULTAS["no_soportada"])
    mensaje = "El asistente admite consultas de plazas vigentes"
    expect(texto(page, mensaje)).to_be_visible(timeout=30000)
    assert publicas(ctx)[-1].status == 200, "La consulta fuera de alcance no respondio 200."
    capturar(page, ctx.salida / "asistente-fuera-de-alcance.png")


def paso_fallo_y_reintento(page, ctx):
    from playwright.sync_api import expect

    consulta = CONSULTAS["listar"]
    with ctx.interrumpir(ctx.db_url):
        consultar(page, consulta)
        expect(page.get_by_role("button", name="Reintentar")).to_be_visible(timeout=30000)
        fallida = publicas(ctx)[-1]
        assert fallida.status == 503, "Con la base caida no respondio 503."
        assert consulta_de(fallida) == consulta, "La solicitud fallida no es la esperada."
    capturar(page, ctx.salida / "asistente-fallo.png")
    campo = page.get_by_role("textbox", name=re.compile("Consulta de plazas"))
    campo.click()
    expect(campo).to_have_value(consulta)
    antes = len(publicas(ctx))
    page.get_by_role("button", name="Reintentar").click()
    expect(page.get_by_label("Plazas encontradas", exact=False).first).to_be_visible(timeout=30000)
    nuevas = publicas(ctx)[antes:]
    assert len(nuevas) == 1, "El reintento envio " + str(len(nuevas)) + " solicitudes."
    assert nuevas[0].status == 200, "El reintento no respondio 200."
    assert consulta_de(nuevas[0]) == consulta, "El reintento cambio la consulta."
    capturar(page, ctx.salida / "asistente-reintento.png")


def paso_regresion(page, ctx):
    from playwright.sync_api import expect

    page.get_by_role("tab", name=re.compile("Plazas")).click()
    expect(page.get_by_role("button", name="Ver detalle").first).to_be_visible(timeout=30000)
    page.get_by_role("button", name="Ver detalle").first.click()
    expect(page.get_by_label(CODIGO, exact=False).first).to_be_visible()
    page.get_by_role("button", name=re.compile("Atr.s|Back")).click()
    page.get_by_role("tab", name=re.compile("Documentos")).click()
    campo = page.get_by_role("textbox", name=re.compile("Consulta documental"))
    expect(campo).to_be_visible(timeout=30000)
    capturar(page, ctx.salida / "regresion-documentos.png")
    listados = [
        r
        for r in ctx.respuestas
        if "/api/v1/plazas" in r.url and r.request.method == "GET" and r.status == 200
    ]
    assert listados, "No se vio el listado de plazas con 200."


PASOS = [
    ("abrir_asistente", abrir_asistente),
    ("asistente_resultado_con_fuente", paso_resultado),
    ("asistente_vacio", paso_vacio),
    ("asistente_fuera_de_alcance", paso_fuera_de_alcance),
    ("asistente_fallo_y_reintento_sin_duplicados", paso_fallo_y_reintento),
    ("regresion_plazas_y_documentos", paso_regresion),
]


def _version(paquete):
    try:
        return importlib.metadata.version(paquete)
    except importlib.metadata.PackageNotFoundError:
        return "no disponible"


def version_flutter():
    ruta = shutil.which("flutter")
    if not ruta:
        return "no disponible"
    try:
        salida = subprocess.run(
            [ruta, "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
            cwd=ROOT,
        )
    except (OSError, subprocess.SubprocessError):
        return "no disponible"
    return (salida.stdout.splitlines() or ["no disponible"])[0]


def ejecutar(args, salida, checks):
    import psycopg
    from playwright.sync_api import sync_playwright

    from tecnologia.infra.acceptance import run, server
    from tecnologia.infra.testing import database_unavailable, temporary_databases

    api_url = f"http://127.0.0.1:{args.api_port}"
    web_url = f"http://127.0.0.1:{args.web_port}"
    entorno = os.environ.copy()
    admin = entorno["WILLAKUY_TEST_ADMIN_URL"]
    extra = {}
    with temporary_databases("recorrido") as urls:
        url = urls["recorrido"]
        nombre = url.rsplit("/", 1)[-1].split("?", 1)[0]
        entorno.update(
            {
                "DATABASE_URL": url,
                "RAG_CORPUS": "aceptacion",
                "WILLAKUY_CORS_ORIGINS": web_url,
                "WILLAKUY_RAG_FACTORY": "willakuy_rag.retrieval:crear_retriever",
                "WILLAKUY_ACCEPTANCE_DIR": str(salida),
                "RAG_MODEL_MANIFEST": str(salida / "modelo-no-disponible.json"),
                "ASISTENTE_SQL_HABILITADO": "true",
            }
        )
        alembic = ["-m", "alembic", "-c", "tecnologia/backend/alembic.ini", "upgrade", "head"]
        run([sys.executable, *alembic], entorno)
        importador = [sys.executable, "-m", "willakuy_backend.importador", CSV]
        semilla = json.loads(run(importador, entorno, expected=1))
        aceptadas = semilla.get("aceptadas", 0)
        estado = "aprobado" if aceptadas > 0 else "fallido"
        checks.append(resultado("csv_sintetico_cargado", estado, f"Filas aceptadas: {aceptadas}."))
        with psycopg.connect(url.replace("postgresql+psycopg://", "postgresql://", 1)) as conexion:
            extra["postgres"] = conexion.execute("SHOW server_version").fetchone()[0]
        api = [
            sys.executable,
            "-m",
            "uvicorn",
            "tecnologia.infra.tests.live_api:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(args.api_port),
        ]
        web = [
            sys.executable,
            "-m",
            "http.server",
            str(args.web_port),
            "--bind",
            "127.0.0.1",
            "--directory",
            str(WEB),
        ]
        with server(api, entorno, api_url + "/api/v1/salud", salida / "api.log"):
            with server(web, entorno, web_url, salida / "web.log"):
                with sync_playwright() as playwright:
                    executable = os.environ.get("CHROMIUM_EXECUTABLE_PATH")
                    navegador = playwright.chromium.launch(
                        headless=True, executable_path=executable
                    )
                    try:
                        extra["chromium"] = navegador.version
                        page = navegador.new_page(viewport={"width": 1280, "height": 1000})
                        ctx = SimpleNamespace(
                            web_url=web_url,
                            salida=salida,
                            db_url=url,
                            interrumpir=database_unavailable,
                            respuestas=[],
                        )
                        prefijo = api_url + "/api/v1/"
                        page.on(
                            "response",
                            lambda r: (
                                ctx.respuestas.append(r) if r.url.startswith(prefijo) else None
                            ),
                        )
                        for nombre_paso, funcion in PASOS:
                            checks.append(paso(nombre_paso, funcion, page, ctx))
                        extra["solicitudes_api"] = [
                            {
                                "metodo": r.request.method,
                                "ruta": r.url.removeprefix(api_url),
                                "estado": r.status,
                            }
                            for r in ctx.respuestas
                        ]
                    finally:
                        navegador.close()
    checks.append(comprobar_db_eliminada(admin, nombre))
    extra["db_temporal"] = nombre
    return extra


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=SALIDA_DEFECTO)
    parser.add_argument("--api-port", type=int, default=8000)
    parser.add_argument("--web-port", type=int, default=8080)
    args = parser.parse_args(argv)
    salida = args.output.resolve()
    salida.mkdir(parents=True, exist_ok=True)
    informe = {
        "fecha_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "codigo_revision": _git("rev-parse", "HEAD"),
        "working_tree_dirty": bool(_git("status", "--porcelain")),
        "python": sys.version.split()[0],
        "httpx": httpx.__version__,
        "playwright": _version("playwright"),
        "flutter": version_flutter(),
        "cierra_s4": False,
    }
    checks = preflight()
    if resumir(checks):
        try:
            informe.update(ejecutar(args, salida, checks))
        except Exception as error:
            mensaje = (str(error).splitlines() or [""])[0][:200]
            checks.append(resultado("ejecucion", "fallido", type(error).__name__ + ": " + mensaje))
    informe["checks"] = checks
    informe["apto"] = resumir(checks)
    destino = salida / "resultado.json"
    destino.write_text(json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for check in checks:
        print(f"[{check['estado']}] {check['nombre']}: {check['detalle']}")
    print(json.dumps({"apto": informe["apto"], "evidencia": str(salida)}))
    return 0 if informe["apto"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

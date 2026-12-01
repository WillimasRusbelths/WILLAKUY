"""3.3: Flutter y API/SQL reales, únicamente sobre una base temporal propia.

El OCR controlado, los PDF y el endpoint de publicación pertenecen a este ensayo.
No se importan desde lib/ ni desde el backend de producción.
"""

import argparse
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

import httpx
import psycopg
from psycopg import sql
from pypdf import PdfWriter
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

API = "http://127.0.0.1:8000"
WEB = "http://localhost:8080"
CORPUS = "williams-seguimientos-33"
BACKEND = "7295be0d5002d71b81c2781862797589783fe307"


def entorno_web(build):
    from fastapi import FastAPI, Request
    from fastapi.responses import Response
    from fastapi.staticfiles import StaticFiles

    app = FastAPI()
    archivos = {}

    async def publicar(numero):
        from willakuy_backend.catalogo_publicaciones import registrar_publicacion
        from willakuy_rag.recuperacion_sql import RecuperadorSql

        writer = PdfWriter()
        writer.add_blank_page(width=400, height=400)
        writer.add_metadata({"/Title": f"Muestra sintética 3.3 versión {numero}"})
        buffer = io.BytesIO()
        writer.write(buffer)
        pdf = buffer.getvalue()
        archivos[f"v{numero}.pdf"] = pdf

        async def ocr_controlado(_pdf):
            return [
                {
                    "pagina": 1,
                    "texto": f"Muestra SINTÉTICA. Versión {numero}. "
                    "Cierre: 15 de diciembre de 2026.",
                    "requiere_revision": False,
                }
            ]

        motor = RecuperadorSql(os.environ["DATABASE_URL"], CORPUS)
        resultado = await motor.incorporar(
            pdf,
            documento_id="doc-seguimiento",
            titulo="Cronograma SINTÉTICO 3.3",
            fuente_url=f"{WEB}/__test__/v{numero}.pdf",
            extraer_paginas=ocr_controlado,
        )
        engine = create_engine(os.environ["DATABASE_URL"])
        try:
            with Session(engine) as session, session.begin():
                from datetime import date

                registrar_publicacion(
                    session,
                    CORPUS,
                    "demo-seguimiento",
                    "doc-seguimiento",
                    tipo="Convocatoria",
                    fecha_publicacion=date(2026, 11, 28),
                    publica=True,
                )
        finally:
            engine.dispose()
        await motor.publicar("doc-seguimiento", resultado["version"], [1])
        return {"version": resultado["version"]}

    @app.on_event("startup")
    async def inicio():
        await publicar(1)

    @app.post("/__test__/publicar")
    async def publicar_prueba(request: Request):
        numero = (await request.json())["version"]
        if type(numero) is not int or not 1 <= numero <= 10:
            return Response(status_code=422)
        return await publicar(numero)

    @app.get("/__test__/{nombre}")
    async def archivo(nombre: str):
        if nombre not in archivos:
            return Response(status_code=404)
        return Response(archivos[nombre], media_type="application/pdf")

    @app.api_route("/api/{ruta:path}", methods=["GET", "POST", "PUT", "DELETE"])
    async def proxy(ruta: str, request: Request):
        headers = {
            k: v
            for k, v in request.headers.items()
            if k.lower() not in {"host", "content-length", "connection"}
        }
        async with httpx.AsyncClient(trust_env=False) as client:
            upstream = await client.request(
                request.method,
                f"{API}/api/{ruta}",
                params=request.query_params,
                headers=headers,
                content=await request.body(),
            )
        headers = {
            k: v
            for k, v in upstream.headers.items()
            if k.lower()
            not in {"content-length", "transfer-encoding", "connection", "content-encoding"}
        }
        return Response(upstream.content, status_code=upstream.status_code, headers=headers)

    app.mount("/", StaticFiles(directory=build, html=True), name="flutter")
    return app


def esperar(url):
    with httpx.Client(trust_env=False) as client:
        for _ in range(100):
            try:
                if client.get(url, timeout=1).status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(0.2)
    raise RuntimeError("No arrancó el entorno aislado del ensayo.")


@contextlib.contextmanager
def proceso(args, env, log):
    with log.open("w") as output:
        child = subprocess.Popen(args, env=env, stdout=output, stderr=subprocess.STDOUT)
        try:
            yield child
        finally:
            child.terminate()
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=5)


def texto(page, valor):
    # Flutter combina textos contiguos en el nombre accesible de un grupo.
    # Buscar el fragmento conserva la comprobación sin depender de su separación DOM.
    return page.get_by_label(re.compile(re.escape(valor))).first


def navegador(output):
    from playwright.sync_api import expect, sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True, executable_path=os.environ.get("WILLAKUY_TEST_CHROMIUM")
        )
        try:
            context = browser.new_context(viewport={"width": 1440, "height": 1000})
            page = context.new_page()
            page.goto(WEB)
            page.locator("flt-semantics-placeholder").evaluate("el => el.click()")
            expect(page.get_by_role("button", name="Explorar", exact=True)).to_be_visible()
            page.get_by_role("button", name="Explorar", exact=True).click()
            page.get_by_role("button", name="Ver publicación", exact=True).click()
            documento = page.get_by_role("switch", name=re.compile("Este documento"))
            convocatoria = page.get_by_role("switch", name=re.compile("Esta convocatoria"))
            documento.scroll_into_view_if_needed()
            documento.click()
            expect(documento).to_be_checked()
            convocatoria.scroll_into_view_if_needed()
            convocatoria.click()
            expect(convocatoria).to_be_checked()
            # Solo se conservan atributos: nunca el valor de la cookie.
            cookie = next(c for c in context.cookies() if c["name"] == "willakuy_instalacion")
            assert cookie["httpOnly"] and cookie["secure"] and cookie["sameSite"] == "Strict"
            page.screenshot(path=str(output / "ficha-seguida.png"))
            for _ in range(2):
                r = context.request.post(f"{WEB}/__test__/publicar", data={"version": 4})
                assert r.status == 200
            page.get_by_role("button", name="Atrás", exact=True).click()
            page.get_by_role("button", name="Seguimientos", exact=True).click()
            expect(texto(page, "Mis seguimientos")).to_be_visible()
            page.get_by_role("button", name=re.compile("Avisos ·")).click()
            expect(texto(page, "1 pendiente · 1 aviso")).to_be_visible()
            context.set_offline(True)
            page.get_by_role("button", name="Actualizar", exact=True).click()
            expect(
                texto(page, "No se pudo conectar. Revisa tu conexión y reintenta.")
            ).to_be_visible()
            expect(texto(page, "1 pendiente · 1 aviso")).to_be_visible()
            page.screenshot(path=str(output / "sin-conexion.png"))
            context.set_offline(False)
            page.get_by_role("button", name="Reintentar", exact=True).click()
            expect(
                texto(page, "No se pudo conectar. Revisa tu conexión y reintenta.")
            ).to_have_count(0)
            page.get_by_role("button", name="Marcar como leído", exact=True).click()
            expect(texto(page, "Nueva versión · Leído")).to_be_visible()
            page.screenshot(path=str(output / "aviso-leido.png"))
            page.reload()
            page.locator("flt-semantics-placeholder").evaluate("el => el.click()")
            page.get_by_role("button", name=re.compile("Avisos · 0 pendientes")).click()
            expect(texto(page, "Nueva versión · Leído")).to_be_visible()
            page.get_by_role("button", name="Ver publicación", exact=True).click()
            expect(texto(page, "Publicaciones relacionadas")).to_be_visible()
            fuente = f"{WEB}/__test__/v4.pdf"
            with context.expect_event("request", predicate=lambda request: request.url == fuente):
                page.get_by_role(
                    "button", name="Abrir fuente de la publicación", exact=True
                ).click()
            original = context.request.get(fuente)
            assert original.status == 200 and "application/pdf" in original.headers["content-type"]
            for ventana in context.pages:
                if ventana != page:
                    ventana.close()
            # Una segunda sesión web recibe únicamente sus propios datos.
            otro = browser.new_context()
            otra_page = otro.new_page()
            otra_page.goto(WEB)
            otra_page.locator("flt-semantics-placeholder").evaluate("el => el.click()")
            otra_page.get_by_role("button", name="Seguimientos", exact=True).click()
            expect(texto(otra_page, "Todavía no sigues")).to_be_visible()
            otro.close()
            return {
                "cookie_http_only_secure_strict": True,
                "doble_alcance_un_aviso": True,
                "lectura_persistente": True,
                "fuente_v4": True,
                "sesiones_aisladas": True,
                "recuperacion_offline": True,
            }
        except Exception:
            if "page" in locals():
                page.screenshot(path=str(output / "fallo.png"))
                (output / "fallo-accesibilidad.txt").write_text(
                    page.locator("body").aria_snapshot()
                )
            raise
        finally:
            browser.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", type=Path)
    parser.add_argument("--flutter", default="flutter")
    parser.add_argument("--output", type=Path, default=Path(".artifacts/williams-3-3"))
    parser.add_argument("--sin-navegador", action="store_true")
    parser.add_argument("--servidor-web", type=Path)
    args = parser.parse_args()
    if args.servidor_web:
        import uvicorn

        uvicorn.run(entorno_web(args.servidor_web), host="127.0.0.1", port=8080, access_log=False)
        return
    if args.backend is None:
        parser.error("Se requiere --backend con el checkout fijado de Juanjo.")
    backend = args.backend.resolve()
    if (backend / ".git").exists():
        assert (
            subprocess.check_output(
                ["git", "-C", str(backend), "rev-parse", "HEAD"], text=True
            ).strip()
            == BACKEND
        )
    app = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    admin = make_url(os.environ["WILLAKUY_TEST_ADMIN_URL"])
    nombre = "willakuy_w33_" + uuid4().hex
    connection = str(admin.set(drivername="postgresql").render_as_string(hide_password=False))
    dburl = admin.set(database=nombre).render_as_string(hide_password=False)
    env = dict(
        os.environ,
        DATABASE_URL=dburl,
        RAG_CORPUS=CORPUS,
        WILLAKUY_RAG_FACTORY="willakuy_rag.recuperacion_sql:crear_retriever",
        WILLAKUY_CORS_ORIGINS=WEB,
        WILLAKUY_LLM_ENABLED="false",
        CI="true",
    )
    reporte = {
        "backend_commit": BACKEND,
        "datos": "sintéticos; extracción OCR controlada en test",
        "cierra_piloto": False,
    }
    with psycopg.connect(connection, autocommit=True) as conn:
        conn.execute(sql.SQL("CREATE DATABASE {} ").format(sql.Identifier(nombre)))
    try:
        subprocess.run(
            [
                sys.executable,
                "-m",
                "alembic",
                "-c",
                str(backend / "tecnologia/backend/alembic.ini"),
                "upgrade",
                "head",
            ],
            env=env,
            check=True,
        )
        with contextlib.ExitStack() as stack:
            stack.enter_context(
                proceso(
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
                        "--no-access-log",
                    ],
                    env,
                    output / "api.log",
                )
            )
            esperar(f"{API}/api/v1/salud")
            stack.enter_context(
                proceso(
                    [
                        sys.executable,
                        str(Path(__file__).resolve()),
                        "--servidor-web",
                        str(app / "build/web"),
                    ],
                    env,
                    output / "web.log",
                )
            )
            esperar(WEB)
            subprocess.run(
                [
                    args.flutter,
                    "--no-version-check",
                    "test",
                    "--no-pub",
                    "--reporter",
                    "expanded",
                    "test/seguimientos_http_real_test.dart",
                    f"--dart-define=SEGUIMIENTOS_API_URL={API}",
                    f"--dart-define=SEGUIMIENTOS_TEST_WEB={WEB}",
                ],
                cwd=app,
                env=env,
                check=True,
            )
            reporte["http_flutter_postgres_real"] = True
            if not args.sin_navegador:
                reporte["navegador"] = navegador(output)
    finally:
        with psycopg.connect(connection, autocommit=True) as conn:
            conn.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(nombre)))
            reporte["base_temporal_eliminada"] = (
                conn.execute(
                    "SELECT count(*) FROM pg_database WHERE datname=%s", (nombre,)
                ).fetchone()[0]
                == 0
            )
        (output / "resultado.json").write_text(
            json.dumps(reporte, ensure_ascii=False, indent=2) + "\n"
        )


if __name__ == "__main__":
    main()

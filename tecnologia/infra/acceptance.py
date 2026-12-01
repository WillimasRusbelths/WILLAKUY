"""Recorridos HTTP y Flutter con API/SQL reales; el modo completo exige E5 real."""

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from contextlib import ExitStack, contextmanager
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

import httpx
import psycopg
from playwright.sync_api import expect, sync_playwright

from tecnologia.infra.testing import ROOT, database_unavailable, temporary_databases


def run(command, environment, *, expected=0):
    result = subprocess.run(command, cwd=ROOT, env=environment, capture_output=True, text=True)
    if result.returncode != expected:
        raise RuntimeError("Falló el comando de aceptación: " + Path(command[0]).name)
    return result.stdout


@contextmanager
def server(command, environment, url, log):
    with log.open("w", encoding="utf-8") as output:
        process = subprocess.Popen(
            command, cwd=ROOT, env=environment, stdout=output, stderr=subprocess.STDOUT
        )
        try:
            for _ in range(100):
                if process.poll() is not None:
                    raise RuntimeError("El servidor de aceptación terminó antes de iniciar.")
                try:
                    if httpx.get(url, timeout=1).status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.2)
            else:
                raise RuntimeError("El servidor de aceptación no está disponible.")
            yield process
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


def esperar_documental(process, api_url, timeout, *, evidencia=None):
    """Espera disponibilidad sin buscar ni cargar pesos mediante una solicitud."""
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("El límite documental debe ser finito y mayor que cero.")
    inicio = time.monotonic()
    limite = inicio + timeout
    registro = {
        "pid": process.pid,
        "limite_segundos": timeout,
        "intentos": 0,
        "resultado": "fallido",
    }
    try:
        with httpx.Client() as client:
            while True:
                if process.poll() is not None:
                    raise RuntimeError("La API terminó durante la espera documental.")
                restante = limite - time.monotonic()
                if restante <= 0:
                    raise RuntimeError("Se agotó el límite de disponibilidad documental.")
                registro["intentos"] += 1
                try:
                    response = client.get(
                        api_url + "/api/v1/documentos/disponibilidad",
                        timeout=min(3, restante),
                    )
                except httpx.TransportError:
                    # Conexión/timeout transitorios; nunca exponer su mensaje.
                    pass
                else:
                    if time.monotonic() >= limite:
                        raise RuntimeError("Se agotó el límite de disponibilidad documental.")
                    if response.status_code == 200:
                        try:
                            valida = response.json() == {"estado": "disponible"}
                        except ValueError:
                            valida = False
                        if not valida:
                            raise RuntimeError(
                                "Respuesta de disponibilidad documental incompatible."
                            )
                        registro["resultado"] = "disponible"
                        return registro
                    if response.status_code != 503:
                        raise RuntimeError("Estado HTTP inesperado al comprobar disponibilidad.")
                time.sleep(min(0.2, max(0, limite - time.monotonic())))
    finally:
        registro["espera_disponibilidad_ms"] = round((time.monotonic() - inicio) * 1000, 2)
        if evidencia is not None:
            evidencia.write_text(
                json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8"
            )


def seleccionar_busqueda_documental(page):
    """Selecciona el GET desde la navegación y el menú visibles del piloto."""
    page.get_by_role("button", name="Consultar", exact=True).click()
    page.get_by_role("button", name="Modo de consulta", exact=True).click()
    opcion = page.get_by_text("Buscar fragmentos", exact=True).or_(
        page.get_by_label("Buscar fragmentos", exact=True)
    )
    opcion.first.click()


def completar_consulta(page, consulta):
    """Escribe en el editor activo de Flutter, también tras vaciar el compositor."""
    campo = page.get_by_role("textbox", name=re.compile("Consulta documental"))
    campo.click()
    expect(campo).to_have_attribute("autocorrect", "on")
    expect(campo).to_be_focused()
    campo.press("ControlOrMeta+A")
    campo.press("Backspace")
    expect(campo).to_have_value("")
    # Flutter puede recrear el editor al enfocarlo o vaciarlo. Esperar al frame
    # evita que la primera tecla llegue al editor anterior bajo carga de CI.
    page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    expect(campo).to_be_focused()
    page.keyboard.insert_text(consulta)
    expect(campo).to_have_value(consulta)
    return campo


def browser_checks(page, web_url, api_url, *, with_model, screenshot):
    responses = []
    page.on(
        "response",
        lambda response: (
            responses.append(response) if response.url.startswith(api_url + "/api/v1/") else None
        ),
    )
    page.goto(web_url, wait_until="networkidle")
    page.locator("flt-semantics-placeholder").evaluate("element => element.click()")
    page.get_by_role("button", name="Plazas", exact=True).click()
    expect(page.get_by_role("button", name="Ver detalle").first).to_be_visible(timeout=30000)
    page.get_by_role("button", name="Ver detalle").first.click()
    expect(page.get_by_label("Código: DEMO-001", exact=False).first).to_be_visible()
    expect(page.get_by_label("Estado: VIGENTE", exact=False).first).to_be_visible()
    source_requests = []
    page.context.on("request", lambda request: source_requests.append(request.url))
    with page.context.expect_page() as opened:
        page.get_by_role("button", name="Abrir fuente").click()
    popup = opened.value
    page.wait_for_timeout(400)
    assert "https://example.org/fixtures/plazas.csv" in source_requests
    popup.close()
    page.get_by_role("button", name=re.compile("Atrás|Back")).click()
    # El dropdown material se presenta como botón en la capa semántica.
    page.get_by_role("button", name=re.compile("Todas las UGEL")).click()
    page.get_by_label("UGEL-DEMO-A", exact=True).last.click()
    expect(page.get_by_label("1 plazas encontradas", exact=False).first).to_be_visible()
    assert any("ugel=UGEL-DEMO-A" in response.url for response in responses)
    seleccionar_busqueda_documental(page)
    query = "Qué formulario se requiere para postular?"
    completar_consulta(page, query)
    with page.expect_request(
        lambda request: (
            request.url.startswith(api_url + "/api/v1/documentos/buscar?")
            and parse_qs(urlsplit(request.url).query).get("q") == [query]
        )
    ):
        page.get_by_role("button", name="Buscar evidencia").click()
    if with_model:
        expect(page.get_by_label("Página 2", exact=False).first).to_be_visible(timeout=60000)
        (screenshot.parent / "documentos-dom.html").write_text(page.content())
        page.screenshot(path=str(screenshot.parent / "documentos.png"), full_page=True)
        expect(page.get_by_label("formulario DEMO-A", exact=False).first).to_be_visible()
        expect(
            page.get_by_label("https://example.org/fixtures/convocatoria-sintetica.pdf").first
        ).to_be_visible()
        assert any(
            "/documentos/buscar" in response.url and response.status == 200
            for response in responses
        )
    else:
        expect(page.get_by_role("button", name="Reintentar")).to_be_visible(timeout=30000)
        assert any(
            "/documentos/buscar" in response.url and response.status == 503
            for response in responses
        )
    page.screenshot(path=str(screenshot), full_page=True)
    return [
        {"path": response.url.removeprefix(api_url), "status": response.status}
        for response in responses
    ]


def process_evidence(output, process, *, failed=False):
    path = output / f"proceso-{process.pid}.json"
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            if not failed or data["estado"] == "fallido":
                assert data["pid"] == process.pid
                return data
        if process.poll() is not None:
            raise RuntimeError("La API terminó antes de registrar su estado.")
        time.sleep(0.05)
    raise RuntimeError("No se registró el estado documental esperado.")


def altered_manifest(valid, destination):
    """Copia aislada con checksum alterado; nunca modifica los pesos originales."""
    data = json.loads(valid.read_text(encoding="utf-8"))
    for name in data["files"]:
        source = valid.parent / name
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        # Copiar configs pequeñas; enlazar pesos solo para lectura, sin duplicar cientos de MB.
        if source.stat().st_size > 1024 * 1024:
            try:
                os.link(source, target)
            except OSError:
                shutil.copy2(source, target)
        else:
            shutil.copy2(source, target)
    data["files"]["config.json"] = "0" * 64
    path = destination / "willakuy-model.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def browser_duplicate_check(page, api_url, output):
    requests = []

    def observe(request):
        if request.url.startswith(api_url + "/api/v1/documentos/buscar?"):
            requests.append(request)

    page.on("request", observe)
    flag = output / "demorar-busqueda"
    flag.touch()
    try:
        completar_consulta(page, "Qué formulario se requiere para postular?")
        button = page.get_by_role("button", name="Buscar evidencia")
        box = button.bounding_box()
        with page.expect_response(
            lambda response: response.url.startswith(api_url + "/api/v1/documentos/buscar?")
        ) as received:
            # Eventos reales consecutivos, sin el auto-wait que serializaría dos locator.click().
            page.mouse.click(
                box["x"] + box["width"] / 2,
                box["y"] + box["height"] / 2,
                click_count=2,
                delay=20,
            )
            expect(button).to_be_disabled()
            page.keyboard.press("Enter")
        assert received.value.status == 200
        expect(button).to_be_enabled()
        expect(page.get_by_label("Página 2", exact=False).first).to_be_visible()
        assert len(requests) == 1, "Se emitió más de una solicitud durante el doble envío."
        return {
            "solicitudes": len(requests),
            "demora_controlada_ms": 750,
            "resultado": "aprobado",
        }
    finally:
        flag.unlink(missing_ok=True)
        page.remove_listener("request", observe)


def failed_model_checks(process, api_url, output):
    telemetry = process_evidence(output, process, failed=True)
    with httpx.Client(base_url=api_url, timeout=15) as client:
        assert client.get("/api/v1/salud").status_code == 200
        assert client.get("/api/v1/catalogos").status_code == 200
        assert client.get("/api/v1/plazas").json()["total"] == 2
        assert client.get("/api/v1/plazas/demo-001").status_code == 200
        for path in [
            "/api/v1/documentos/disponibilidad",
            "/api/v1/documentos/buscar?q=formulario",
        ]:
            response = client.get(path)
            assert response.status_code == 503
            assert response.json()["codigo"] == "SERVICIO_NO_DISPONIBLE"
            assert response.json()["mensaje"] == "Servicio temporalmente no disponible."
        assert client.get("/api/v1/documentos/buscar?q=").status_code == 422
    assert telemetry["cargas_e5"] == 0 and telemetry["busquedas"] == 0
    return telemetry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--without-model", action="store_true")
    parser.add_argument(
        "--documental-timeout",
        type=float,
        default=120,
        help="Límite operativo en segundos para disponibilidad documental (defecto: 120).",
    )
    parser.add_argument("--output", type=Path, default=Path("/tmp/willakuy-acceptance"))
    args = parser.parse_args()
    if not math.isfinite(args.documental_timeout) or args.documental_timeout <= 0:
        parser.error("--documental-timeout debe ser finito y mayor que cero.")
    if not (ROOT / "tecnologia/app/build/web/index.html").exists():
        parser.error("Compile Flutter web con API_BASE_URL=http://127.0.0.1:8000 primero.")
    if not args.without_model and not os.environ.get("RAG_MODEL_MANIFEST"):
        parser.error("Configure RAG_MODEL_MANIFEST con el modelo E5 real verificado.")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    environment = os.environ.copy()
    api_url, web_url = "http://127.0.0.1:8000", "http://127.0.0.1:8080"
    with temporary_databases("acceptance") as urls:
        environment.update(
            {
                "DATABASE_URL": urls["acceptance"],
                "RAG_CORPUS": "aceptacion",
                "WILLAKUY_CORS_ORIGINS": web_url,
                "WILLAKUY_RAG_FACTORY": "willakuy_rag.retrieval:crear_retriever",
                "WILLAKUY_ACCEPTANCE_DIR": str(output),
            }
        )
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
            environment,
        )
        seed = run(
            [
                sys.executable,
                "-m",
                "willakuy_backend.importador",
                "tecnologia/rag/tests/fixtures/plazas-sinteticas.csv",
            ],
            environment,
            expected=1,
        )
        assert json.loads(seed)["aceptadas"] == 4
        metadata = json.loads((ROOT / "tecnologia/rag/tests/fixtures/api.json").read_text())[
            "documento"
        ]
        report = {
            "modo": "parcial_sin_modelo" if args.without_model else "real",
            "codigo_revision": run(["git", "rev-parse", "HEAD"], environment).strip(),
            "working_tree_dirty": bool(run(["git", "status", "--porcelain"], environment).strip()),
            "csv": json.loads(seed),
            "checks": [],
            "timeout_cliente_segundos": 15,
            "dataset_sha256": hashlib.sha256(
                (ROOT / "tecnologia/rag/tests/fixtures/evaluacion.json").read_bytes()
            ).hexdigest(),
        }
        if not args.without_model:
            ingestion = run(
                [
                    sys.executable,
                    "-m",
                    "willakuy_rag.cli",
                    "ingerir",
                    "tecnologia/rag/tests/fixtures/convocatoria-sintetica.pdf",
                    "--documento-id",
                    metadata["documento_id"],
                    "--titulo",
                    metadata["titulo"],
                    "--fuente-url",
                    metadata["fuente_url"],
                ],
                environment,
            )
            report["ingesta_pdf"] = json.loads(ingestion)
            manifest = json.loads(Path(environment["RAG_MODEL_MANIFEST"]).read_text())
            suite = json.loads((ROOT / "tecnologia/rag/tests/fixtures/evaluacion.json").read_text())
            dsn = urls["acceptance"].replace("postgresql+psycopg://", "postgresql://", 1)
            with psycopg.connect(dsn) as connection:
                database_version = connection.execute("SHOW server_version").fetchone()[0]
                report["pgvector_version"] = connection.execute(
                    "SELECT extversion FROM pg_extension WHERE extname='vector'"
                ).fetchone()[0]
                report["alembic_revision"] = connection.execute(
                    "SELECT version_num FROM alembic_version"
                ).fetchone()[0]
            provider_metadata = {
                "corpus_version": suite["corpus_version"],
                "codigo_revision": report["codigo_revision"],
                "working_tree_dirty": report["working_tree_dirty"],
                "paquete_version": version("willakuy-rag"),
                "db_version": database_version,
                "modelo": {
                    "nombre": manifest["model_id"],
                    "revision": manifest["revision"],
                    "dimension": manifest["dimension"],
                    "normalizado": manifest["normalize"],
                },
            }
            metadata_path = output / "metadata-real.json"
            metadata_path.write_text(json.dumps(provider_metadata, ensure_ascii=False, indent=2))
            for state in ["cargado", "vacio"]:
                evaluation_env = environment | {
                    "RAG_CORPUS": "aceptacion" if state == "cargado" else "aceptacion_vacia"
                }
                run(
                    [
                        sys.executable,
                        "-m",
                        "tecnologia.rag.tests.evaluation",
                        "--proveedor",
                        "willakuy_rag.retrieval:crear_retriever",
                        "--modo",
                        "real",
                        "--corpus-estado",
                        state,
                        "--metadata",
                        str(metadata_path),
                        "--salida",
                        str(output / f"real-{state}.json"),
                    ],
                    evaluation_env,
                )
            invalid_pdf = output / "invalido.pdf"
            invalid_pdf.write_text("Archivo sintético inválido para comprobar el rechazo.")
            rejected = run(
                [
                    sys.executable,
                    "-m",
                    "willakuy_rag.cli",
                    "ingerir",
                    str(invalid_pdf),
                    "--documento-id",
                    "rechazado",
                    "--titulo",
                    "PDF sintético inválido",
                    "--fuente-url",
                    "https://example.org/invalido.pdf",
                ],
                environment,
                expected=2,
            )
            assert json.loads(rejected)["codigo"] == "ENTRADA_INVALIDA"
            report["checks"].extend(
                [
                    "evaluador_real_cargado",
                    "evaluador_real_vacio",
                    "pdf_invalido_rechazado",
                ]
            )
        else:
            environment["RAG_MODEL_MANIFEST"] = str(output / "modelo-no-disponible.json")
        with ExitStack() as stack:
            api = stack.enter_context(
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
                    environment,
                    api_url + "/api/v1/salud",
                    output / "api.log",
                )
            )
            stack.enter_context(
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
                    environment,
                    web_url,
                    output / "web.log",
                )
            )
            with httpx.Client(base_url=api_url, timeout=90) as client:
                assert client.get("/api/v1/salud").status_code == 200
                filtered = client.get("/api/v1/plazas", params={"ugel": "UGEL-DEMO-A"})
                assert [p["id"] for p in filtered.json()["plazas"]] == ["demo-001"]
                assert client.get("/api/v1/plazas/demo-privada").status_code == 404
                assert (
                    client.get("/api/v1/plazas", params={"ugel": "no-existe"}).json()["total"] == 0
                )
                assert client.get("/api/v1/documentos/buscar", params={"q": ""}).status_code == 422
                report["checks"].extend(
                    [
                        "salud_sql_200",
                        "filtro_plaza",
                        "privada_404",
                        "filtro_vacio",
                        "consulta_invalida_422",
                    ]
                )
                if not args.without_model:
                    preparing = client.get("/api/v1/documentos/disponibilidad")
                    # El modelo real sigue cargándose mientras salud/plazas ya responden.
                    assert preparing.status_code == 503
                    assert client.get("/api/v1/documentos/buscar?q=formulario").status_code == 503
                    report["checks"].append("sql_operativo_durante_preparacion_real")
                with database_unavailable(urls["acceptance"]):
                    assert client.get("/api/v1/salud").status_code == 503
                    assert client.get("/api/v1/plazas").status_code == 503
                assert client.get("/api/v1/salud").status_code == 200
                report["checks"].append("db_caida_503_y_recuperacion_200")
            if not args.without_model:
                report["disponibilidad_documental"] = [
                    esperar_documental(
                        api,
                        api_url,
                        args.documental_timeout,
                        evidencia=output / "disponibilidad-inicial.json",
                    )
                ]
                report["checks"].append("disponibilidad_documental_inicial_200")
            with sync_playwright() as playwright:
                executable = os.environ.get("CHROMIUM_EXECUTABLE_PATH")
                browser = playwright.chromium.launch(headless=True, executable_path=executable)
                try:
                    page = browser.new_page(viewport={"width": 1280, "height": 1000})
                    report["browser_http"] = browser_checks(
                        page,
                        web_url,
                        api_url,
                        with_model=not args.without_model,
                        screenshot=output / "recorrido.png",
                    )
                    if not args.without_model:
                        initial = process_evidence(output, api)
                        assert initial["cargas_e5"] == 1 and initial["busquedas"] == 1
                        assert initial["latencia_primera_busqueda_ms"] < 15000
                        report["primera_busqueda_frio"] = initial
                        report["doble_envio"] = browser_duplicate_check(page, api_url, output)
                        report["checks"].append("doble_envio_flutter_una_solicitud")
                        with httpx.Client(base_url=api_url, timeout=15) as client:
                            with database_unavailable(urls["acceptance"]):
                                for path in [
                                    "/api/v1/salud",
                                    "/api/v1/plazas",
                                    "/api/v1/documentos/disponibilidad",
                                    "/api/v1/documentos/buscar?q=formulario",
                                ]:
                                    assert client.get(path).status_code == 503
                            assert client.get("/api/v1/salud").status_code == 200
                            assert (
                                client.get("/api/v1/documentos/disponibilidad").status_code == 200
                            )
                            result = client.get("/api/v1/documentos/buscar?q=formulario").json()
                            assert any(item["pagina"] == 2 for item in result["resultados"])
                        after = process_evidence(output, api)
                        assert after["cargas_e5"] == initial["cargas_e5"] == 1
                        report["db_recuperada_modelo_residente"] = after
                        report["checks"].append("db_documental_caida_recuperada_sin_recarga")
                    api.terminate()
                    api.wait(timeout=10)
                    completar_consulta(page, "Qué formulario se requiere para postular?")
                    page.get_by_role("button", name="Buscar evidencia").click()
                    expect(page.get_by_role("button", name="Reintentar")).to_be_visible()
                    if not args.without_model:
                        with TemporaryDirectory(prefix="willakuy-model-fault-") as temporary:
                            corrupt = altered_manifest(
                                Path(environment["RAG_MODEL_MANIFEST"]),
                                Path(temporary) / "alterado",
                            )
                            report["fallos_modelo"] = []
                            for label, manifest_path in [
                                ("ausente", Path(temporary) / "ausente.json"),
                                ("alterado", corrupt),
                            ]:
                                failed_env = environment | {
                                    "RAG_MODEL_MANIFEST": str(manifest_path)
                                }
                                with server(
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
                                    failed_env,
                                    api_url + "/api/v1/salud",
                                    output / f"api-{label}.log",
                                ) as failed_api:
                                    evidence = failed_model_checks(failed_api, api_url, output)
                                    completar_consulta(page, "borrador que no debe enviarse")
                                    with page.expect_response(
                                        lambda r: "/documentos/buscar?" in r.url
                                    ) as response:
                                        page.get_by_role("button", name="Reintentar").click()
                                    assert response.value.status == 503
                                    assert parse_qs(urlsplit(response.value.url).query)["q"] == [
                                        "Qué formulario se requiere para postular?"
                                    ]
                                    expect(
                                        page.get_by_role("button", name="Reintentar")
                                    ).to_be_visible()
                                    report["fallos_modelo"].append({"escenario": label, **evidence})
                            report["checks"].extend(
                                [
                                    "modelo_ausente_sql_operativo",
                                    "modelo_alterado_sql_operativo",
                                ]
                            )
                    with server(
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
                        environment,
                        api_url + "/api/v1/salud",
                        output / "api-restart.log",
                    ) as api_restart:
                        if not args.without_model:
                            report["disponibilidad_documental"].append(
                                esperar_documental(
                                    api_restart,
                                    api_url,
                                    args.documental_timeout,
                                    evidencia=output / "disponibilidad-reinicio.json",
                                )
                            )
                            report["checks"].append("disponibilidad_documental_reinicio_200")
                        page.get_by_role("button", name="Reintentar").click()
                        if not args.without_model:
                            expect(page.get_by_label("Página 2", exact=False).first).to_be_visible(
                                timeout=60000
                            )
                            recovered = process_evidence(output, api_restart)
                            assert recovered["pid"] != initial["pid"]
                            assert recovered["cargas_e5"] == 1 and recovered["busquedas"] == 1
                            assert recovered["latencia_primera_busqueda_ms"] < 15000
                            assert recovered["firma_modelo"] == initial["firma_modelo"]
                            report["primera_busqueda_reinicio"] = recovered
                            report["checks"].append(
                                "recuperacion_modelo_reinicio_primera_busqueda_flutter"
                            )
                    report["checks"].append("browser_caida_y_reintento")
                except Exception as error:
                    page.screenshot(path=str(output / "browser-error.png"), full_page=True)
                    (output / "browser-error.txt").write_text(
                        type(error).__name__ + ": " + str(error)
                    )
                    raise
                finally:
                    browser.close()
            dsn = urls["acceptance"].replace("postgresql+psycopg://", "postgresql://", 1)
            with psycopg.connect(dsn) as connection:
                report["db_version"] = connection.execute("SHOW server_version").fetchone()[0]
    (output / "resultado.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(
        json.dumps(
            {"resultado": "aprobado", "modo": report["modo"], "evidencia": str(output)},
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(
            "Aceptación no completada: "
            + type(error).__name__
            + ". Revise los logs locales y requisitos; no se atribuye éxito.",
            file=sys.stderr,
        )
        raise SystemExit(1)

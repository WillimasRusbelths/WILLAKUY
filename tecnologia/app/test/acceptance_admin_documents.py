"""ADM-12 en Chromium: selector real y transporte, con HTTP/sesión sintéticos.

No acredita backend ADM-06, almacenamiento ni login Google reales.
"""

import argparse
import hashlib
import json
import re
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

CSRF = "a" * 64


def pdf_sintetico():
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] >>",
    ]
    result = b"%PDF-1.4\n"
    offsets = [0]
    for n, obj in enumerate(objects, 1):
        offsets.append(len(result))
        result += f"{n} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(result)
    result += b"xref\n0 4\n0000000000 65535 f \n"
    result += b"".join(f"{offset:010} 00000 n \n".encode() for offset in offsets[1:])
    result += f"trailer\n<< /Size 4 /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return result


def document(n):
    return dict(
        id=f"doc-{n}",
        publicacion_id=None,
        titulo=f"Resolución sintética {n}",
        tipo="Resolución",
        ugel="Huamanga",
        fecha_documento="2026-11-30",
        fuente_oficial_url=None,
        estado_documento="borrador",
        estado_ocr=None,
        revision=1,
        cargado_en="2026-12-02T02:30:00Z",
        publicado_en=None,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--browser-executable")
    parser.add_argument("--web", type=Path, default=Path("tecnologia/app/build/adm12"))
    parser.add_argument("--output", type=Path, default=Path(".artifacts/admin12"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(args.web.resolve()), **kw)

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    origin = f"http://127.0.0.1:{server.server_port}"
    pdf = pdf_sintetico()
    report = {
        "apto": False,
        "http_controlado": True,
        "google_real": False,
        "backend_adm06_real": False,
        "pdf_sha256": hashlib.sha256(pdf).hexdigest(),
        "casos": [],
    }
    requests = []
    scenario = {"status": 201, "get_status": 200}

    def respond(route):
        req = route.request
        requests.append({"metodo": req.method, "url": req.url})
        headers = req.all_headers()
        assert "authorization" not in headers
        assert "willakuy_admin=sintetica" in headers.get("cookie", "")
        if req.method == "GET":
            if scenario["get_status"] != 200:
                return route.fulfill(
                    status=scenario["get_status"],
                    json={"codigo": "sesion_vencida", "id_solicitud": "r-1"},
                )
            params = parse_qs(urlsplit(req.url).query)
            page = int(params.get("pagina", ["1"])[0])
            items = [document(i) for i in range(1, 22)]
            if params.get("q") == ["sin coincidencia"]:
                items = []
            return route.fulfill(
                json={
                    "pagina": page,
                    "tamano": 20,
                    "total": len(items),
                    "items": items[(page - 1) * 20 : page * 20],
                }
            )
        assert req.method == "POST"
        assert req.headers.get("x-csrf-token") == CSRF
        assert req.headers["content-type"].startswith("multipart/form-data; boundary=")
        assert pdf in req.post_data_buffer
        assert b'name="archivo"; filename="sintetico.pdf"' in req.post_data_buffer
        assert b"application/pdf" in req.post_data_buffer
        assert b"fecha_documento" not in req.post_data_buffer
        assert b"Borrador sint\xc3\xa9tico" in req.post_data_buffer
        assert b"Resoluci\xc3\xb3n" in req.post_data_buffer
        if scenario["status"] in (200, 201):
            return route.fulfill(status=scenario["status"], json=document(22))
        return route.fulfill(
            status=scenario["status"],
            json={"codigo": "servicio_no_disponible", "id_solicitud": "r-2"},
        )

    def document_text(page, label, *, exact=True):
        return page.get_by_text(label, exact=exact).or_(page.get_by_label(label, exact=exact)).first

    def document_title(page, number):
        title = re.compile(rf"^Resolución sintética {number}(?:\s|$)")
        return (
            page.get_by_role("cell", name=title)
            .or_(page.get_by_text(title).or_(page.get_by_label(title)))
            .first
        )

    def scroll_panel(page, viewport, delta):
        page.mouse.move(viewport["width"] // 2, viewport["height"] - 100)
        page.mouse.wheel(0, delta)

    def active_flutter_editor(page, name):
        # Flutter may replace the accessibility textbox with its active editor.
        field = page.get_by_role("textbox", name=name, exact=True)
        field.click()
        editor = page.locator("input:focus, textarea:focus")
        expect(editor).to_have_count(1)
        return editor

    def fill_flutter(page, name, value):
        editor = active_flutter_editor(page, name)
        page.keyboard.press("ControlOrMeta+A")
        page.keyboard.press("Backspace")
        expect(editor).to_have_value("")
        page.keyboard.insert_text(value)
        expect(editor).to_have_value(value)

    def respond_with_diagnostics(route):
        try:
            respond(route)
        except Exception as exc:
            report.setdefault("errores_http", []).append(str(exc) or type(exc).__name__)
            route.abort()
            raise

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=args.browser_executable)
            for name, viewport in [
                ("escritorio", {"width": 1440, "height": 1000}),
                ("movil", {"width": 390, "height": 844}),
            ]:
                context = browser.new_context(viewport=viewport)
                context.add_cookies(
                    [
                        {
                            "name": "willakuy_admin",
                            "value": "sintetica",
                            "url": origin,
                            "httpOnly": True,
                        }
                    ]
                )
                page = context.new_page()
                page.on("pageerror", lambda e: report.setdefault("errores_js", []).append(str(e)))
                page.route("**/api/v1/admin/documentos**", respond_with_diagnostics)
                try:
                    page.goto(origin)
                    expect(page.get_by_role("button", name="Nueva publicación")).to_be_visible(
                        timeout=30000
                    )
                    expect(document_title(page, 1)).to_be_visible(timeout=10000)
                    page.screenshot(
                        path=str(args.output / f"{name}-documentos.png"), full_page=True
                    )
                    next_page = page.get_by_role("button", name="Siguiente", exact=True)
                    scroll_panel(page, viewport, 10000)
                    expect(next_page).to_be_in_viewport()
                    next_page.click()
                    scroll_panel(page, viewport, -10000)
                    expect(document_title(page, 21)).to_be_visible()
                    fill_flutter(page, "Buscar documentos", "sin coincidencia")
                    page.get_by_role("button", name="Aplicar filtros").click()
                    expect(
                        document_text(page, "No hay documentos con estos filtros.")
                    ).to_be_visible()
                    page.get_by_role("button", name="Nueva publicación", exact=True).click()
                    with page.expect_file_chooser() as chooser:
                        page.get_by_role("button", name="Seleccionar PDF").click()
                    chooser.value.set_files(
                        {"name": "sintetico.pdf", "mimeType": "application/pdf", "buffer": pdf}
                    )
                    fill_flutter(page, "Título *", "Borrador sintético")
                    fill_flutter(page, "Tipo de documento *", "Resolución")
                    page.screenshot(
                        path=str(args.output / f"{name}-formulario.png"), full_page=True
                    )
                    page.get_by_role("button", name="Volver a documentos").click()
                    page.get_by_role("button", name="Nueva publicación", exact=True).click()
                    expect(active_flutter_editor(page, "Título *")).to_have_value(
                        "Borrador sintético"
                    )
                    scenario["status"] = 503
                    before = sum(r["metodo"] == "POST" for r in requests)
                    page.get_by_role("button", name="Guardar borrador", exact=True).click()
                    expect(
                        document_text(page, "No sabemos si el servidor", exact=False)
                    ).to_be_visible()
                    expect(
                        page.get_by_role("button", name="Guardar borrador", exact=True)
                    ).to_be_disabled()
                    assert sum(r["metodo"] == "POST" for r in requests) == before + 1
                    page.get_by_role(
                        "button", name="Revisé el listado; habilitar reintento"
                    ).click()
                    page.get_by_role("button", name="Confirmar reintento").click()
                    scenario["status"] = 201
                    with page.expect_response(
                        lambda response: (
                            response.url.endswith("/api/v1/admin/documentos")
                            and response.request.method == "POST"
                        )
                    ) as saved:
                        page.get_by_role("button", name="Guardar borrador", exact=True).click()
                    assert saved.value.status == 201
                    assert sum(r["metodo"] == "POST" for r in requests) == before + 2
                    expect(document_text(page, "Borrador guardado", exact=False)).to_be_visible()
                    expect(page.get_by_role("button", name="Cargar otro PDF")).to_be_visible()
                    page.screenshot(path=str(args.output / f"{name}-guardado.png"), full_page=True)
                    report["casos"].append(
                        {
                            "vista": name,
                            "resultado": "aprobado",
                            "selector_real": True,
                            "paginacion": True,
                            "vacio": True,
                            "formulario_conservado": True,
                            "reintento_explicito": True,
                        }
                    )
                except Exception:
                    report["fallo_chromium"] = page.locator("body").aria_snapshot()
                    page.screenshot(path=str(args.output / f"{name}-fallo.png"))
                    raise
                context.close()
            browser.close()
        report["apto"] = True
    finally:
        server.shutdown()
        report["solicitudes"] = requests
        (args.output / "resultado.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2)
        )
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()

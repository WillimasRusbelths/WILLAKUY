"""ADM-11/14: Flutter web y backend fijado con identidad Google controlada."""

import argparse
import json
import mimetypes
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

BACKEND_SHA = "60cb81541f15820de41dc3ebf2ea5fc298323589"
ORIGIN = "https://willakuy.test"
CLIENT_ID = "123-test.apps.googleusercontent.com"
MAIL = "admin-demo@example.org"

SDK_CONTROLADO = """
window.google = {accounts: {id: {
  initialize: function(config) { this.config = config; },
  renderButton: function(parent, options) {
    const config = this.config;
    const button = document.createElement('button');
    button.textContent = 'Continuar con Google';
    button.style.cssText = 'background:white;border:1px solid #cbd5e1;border-radius:24px;'
      + 'height:44px;width:100%;color:#102b46;font:500 15px Arial;cursor:pointer';
    button.onclick = async () => {
      const result = await fetch('/__test/credential', {method:'POST',
        body:JSON.stringify({nonce:config.nonce, account:window.__testAccount || 'admin'})});
      config.callback({credential:await result.text()});
    };
    parent.replaceChildren(button);
  }
}}};
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path(".artifacts/admin11"))
    args = parser.parse_args()
    backend = args.backend.resolve()
    assert (
        subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=backend, text=True).strip()
        == BACKEND_SHA
    )
    sys.path.insert(0, str(backend))
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from fastapi.testclient import TestClient
    from google.auth import crypt, jwt
    from playwright.sync_api import expect, sync_playwright
    from sqlalchemy import text
    from sqlalchemy.orm import Session
    from willakuy_backend.admin import identidad, sesiones
    from willakuy_backend.api import create_app
    from willakuy_backend.config import Settings

    from tecnologia.infra.testing import temporary_databases

    root = Path(__file__).resolve().parents[3]
    web = root / "tecnologia/app/build/web"
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    report = {
        "apto": False,
        "backend_commit": BACKEND_SHA,
        "google_real": False,
        "google_controlado": True,
        "base_datos": "PostgreSQL temporal real",
        "casos": [],
    }
    errors = []
    with temporary_databases("admin11") as urls:
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=backend / "tecnologia/backend",
            env=os.environ | {"DATABASE_URL": urls["admin11"]},
            check=True,
        )
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        public = key.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        original_fetch = identidad.id_token._fetch_certs
        # Firma, issuer, audience y exp se verifican con la biblioteca real.
        # Solo el certificado del proveedor es sintético.
        identidad.id_token._fetch_certs = lambda *_: {"admin11-sintetica": public}
        signer = crypt.RSASigner(key, "admin11-sintetica")
        app = create_app(
            Settings(urls["admin11"], admin_google_cliente=CLIENT_ID, admin_origen=ORIGIN)
        )
        try:
            with TestClient(app, base_url=ORIGIN) as api, sync_playwright() as playwright:
                with Session(app.state.engine) as db, db.begin():
                    assert sesiones.bootstrap(db, MAIL, datetime.now(UTC))
                browser = playwright.chromium.launch()
                context = browser.new_context(viewport={"width": 1440, "height": 1000})
                outage = {"logout": False}
                requests = []

                def route_request(route):
                    req = route.request
                    parsed = urlsplit(req.url)
                    if parsed.netloc == "accounts.google.com" and parsed.path == "/gsi/client":
                        route.fulfill(
                            status=200, content_type="application/javascript", body=SDK_CONTROLADO
                        )
                    elif parsed.netloc != "willakuy.test":
                        route.abort()
                    elif parsed.path == "/__test/credential":
                        body = json.loads(req.post_data)
                        allowed = body["account"] == "admin"
                        now = int(time.time())
                        token = jwt.encode(
                            signer,
                            {
                                "iss": "https://accounts.google.com",
                                "aud": CLIENT_ID,
                                "iat": now - 30,
                                "exp": now + 120,
                                "nonce": body["nonce"],
                                "sub": "admin11" if allowed else "visitante11",
                                "email": MAIL if allowed else "visitante@example.org",
                                "email_verified": True,
                                "hd": "example.org",
                            },
                        ).decode()
                        route.fulfill(status=200, content_type="text/plain", body=token)
                    elif parsed.path.startswith("/api/"):
                        if parsed.path.endswith("/sesion/cerrar") and outage["logout"]:
                            route.fulfill(
                                status=503,
                                content_type="application/json",
                                body=json.dumps({"codigo": "servicio_no_disponible"}),
                            )
                            return
                        # Usar exclusivamente las cookies enviadas por Chromium.
                        api.cookies.clear()
                        response = api.request(
                            req.method,
                            req.url,
                            content=req.post_data_buffer,
                            headers=req.all_headers(),
                            follow_redirects=False,
                        )
                        requests.append(
                            {
                                "method": req.method,
                                "path": parsed.path,
                                "status": response.status_code,
                            }
                        )
                        headers = {}
                        for k, v in response.headers.multi_items():
                            if k not in {"content-length", "content-encoding", "transfer-encoding"}:
                                headers[k] = headers[k] + "\n" + v if k in headers else v
                        route.fulfill(
                            status=response.status_code, headers=headers, body=response.content
                        )
                    else:
                        relative = parsed.path.lstrip("/")
                        file = web / (
                            "index.html" if relative in {"", "admin", "admin/"} else relative
                        )
                        if not file.is_file() or not file.resolve().is_relative_to(web):
                            route.fulfill(status=404, body="No disponible")
                        else:
                            mime = mimetypes.guess_type(str(file))[0] or "application/octet-stream"
                            route.fulfill(status=200, content_type=mime, body=file.read_bytes())

                context.route("**/*", route_request)
                page = context.new_page()
                page.on("pageerror", lambda e: errors.append(str(e)))

                def semantics():
                    page.wait_for_function(
                        "document.querySelector('flt-semantics-placeholder') !== null"
                    )
                    page.evaluate("document.querySelector('flt-semantics-placeholder').click()")
                    expect(page.get_by_role("button", name="Avisos · 0 pendientes")).to_be_visible(
                        timeout=30000
                    )

                def visible_admin_message(value):
                    return page.get_by_text(value, exact=False).last

                def case(name):
                    report["casos"].append({"caso": name, "aprobado": True})

                try:
                    page.goto(ORIGIN)
                    semantics()
                    logo = page.locator('[flt-semantics-identifier="willakuy-admin-logo"]')
                    logo.click()
                    expect(page.get_by_text("Acceso administrativo", exact=True)).to_have_count(0)
                    logo.hover()
                    page.mouse.down()
                    page.wait_for_timeout(1000)
                    page.mouse.up()
                    expect(page.get_by_text("Acceso administrativo", exact=True)).to_have_count(0)
                    case("clic corto conserva portal")
                    logo.hover()
                    page.mouse.down()
                    expect(page.get_by_text("Acceso administrativo", exact=True)).to_be_visible(
                        timeout=10000
                    )
                    page.mouse.up()
                    expect(
                        page.get_by_role("button", name="Continuar con Google", exact=True)
                    ).to_be_visible()
                    page.screenshot(path=str(output / "web-acceso.png"))
                    case("logo sostenido y modal centrado")
                    page.keyboard.press("Escape")
                    expect(page.get_by_text("Acceso administrativo", exact=True)).to_have_count(0)
                    case("Escape cierra modal")
                    logo.hover()
                    page.mouse.down()
                    expect(page.get_by_text("Acceso administrativo", exact=True)).to_be_visible(
                        timeout=10000
                    )
                    page.mouse.up()
                    page.evaluate("window.__testAccount = 'visitante'")
                    page.get_by_role("button", name="Continuar con Google", exact=True).click()
                    expect(
                        visible_admin_message("Tu cuenta no tiene acceso administrativo.")
                    ).to_be_visible()
                    page.screenshot(path=str(output / "web-denegado.png"))
                    case("Google válido sin permiso devuelve 403")
                    page.get_by_role("button", name="Usar otra cuenta", exact=True).click()
                    page.evaluate("window.__testAccount = 'admin'")
                    page.get_by_role("button", name="Continuar con Google", exact=True).click()
                    expect(
                        page.get_by_role("heading", name="Sesión administrativa activa", exact=True)
                    ).to_be_visible()
                    expect(page).to_have_url(ORIGIN + "/admin")
                    page.screenshot(path=str(output / "web-sesion.png"))
                    assert "willakuy_admin=" not in page.evaluate("document.cookie")
                    assert page.evaluate("window.localStorage.length") == 0
                    case("sesión HttpOnly y ruta admin")
                    page.reload()
                    # La semántica se habilita de nuevo en el documento recargado.
                    page.wait_for_function(
                        "document.querySelector('flt-semantics-placeholder') !== null"
                    )
                    page.evaluate("document.querySelector('flt-semantics-placeholder').click()")
                    expect(
                        page.get_by_role("heading", name="Sesión administrativa activa", exact=True)
                    ).to_be_visible(timeout=30000)
                    case("refresh admin restaura sesión")
                    with app.state.engine.begin() as conn:
                        conn.execute(
                            text(
                                "UPDATE admin_sesion SET actividad_en = "
                                "now() - interval '31 minutes'"
                            )
                        )
                    page.reload()
                    page.wait_for_function(
                        "document.querySelector('flt-semantics-placeholder') !== null"
                    )
                    page.evaluate("document.querySelector('flt-semantics-placeholder').click()")
                    expect(visible_admin_message("Tu sesión ha vencido.")).to_be_visible(
                        timeout=30000
                    )
                    expect(page.get_by_text(MAIL, exact=True)).to_have_count(0)
                    case("401 vencida elimina datos privados")
                    page.get_by_role("button", name="Volver a intentarlo", exact=True).click()
                    page.get_by_role("button", name="Continuar con Google", exact=True).click()
                    expect(
                        page.get_by_role("heading", name="Sesión administrativa activa", exact=True)
                    ).to_be_visible()
                    outage["logout"] = True
                    page.get_by_role("button", name="Cerrar sesión", exact=True).click()
                    expect(
                        visible_admin_message("No pudimos confirmar el cierre de sesión.")
                    ).to_be_visible()
                    outage["logout"] = False
                    page.get_by_role("button", name="Cerrar sesión", exact=True).click()
                    expect(
                        page.get_by_role("heading", name="Sesión administrativa activa", exact=True)
                    ).to_have_count(0)
                    case("cierre fallido recuperable y cierre real")
                    page.set_viewport_size({"width": 390, "height": 844})
                    page.goto(ORIGIN + "/admin")
                    page.wait_for_function(
                        "document.querySelector('flt-semantics-placeholder') !== null"
                    )
                    page.evaluate("document.querySelector('flt-semantics-placeholder').click()")
                    expect(
                        page.get_by_role("button", name="Continuar con Google", exact=True)
                    ).to_be_visible(timeout=30000)
                    page.screenshot(path=str(output / "movil-acceso.png"))
                    case("acceso en navegador móvil")
                    page.set_viewport_size({"width": 1440, "height": 1000})

                    def button(name):
                        return page.get_by_role("button", name=name, exact=True)

                    def team_message(value):
                        return (
                            page.get_by_text(value)
                            .or_(page.get_by_role("group", name=value))
                            .or_(page.get_by_label(value))
                            .last
                        )

                    def enter(label, value):
                        page.get_by_role("textbox", name=label, exact=True).click()
                        # Flutter can replace the semantics field with its active editor.
                        editor = page.locator("input:focus, textarea:focus")
                        expect(editor).to_have_count(1)
                        editor.press_sequentially(value)
                        expect(editor).to_have_value(value)

                    def active_session():
                        expect(
                            page.get_by_role(
                                "heading", name="Sesión administrativa activa", exact=True
                            )
                        ).to_be_visible()

                    def open_admin():
                        page.goto(ORIGIN + "/admin")
                        page.wait_for_function(
                            "document.querySelector('flt-semantics-placeholder') !== null"
                        )
                        page.evaluate("document.querySelector('flt-semantics-placeholder').click()")

                    page.evaluate("window.__testAccount = 'admin'")
                    button("Continuar con Google").click()
                    active_session()
                    button("Administradores").click()
                    expect(team_message("Último administrador activo")).to_be_visible()
                    with app.state.engine.begin() as conn:
                        conn.execute(
                            text(
                                "UPDATE admin_sesion SET reautenticada_en = "
                                "now() - interval '6 minutes'"
                            )
                        )
                    button("Autorizar administrador").click()
                    enter("Correo de Google", "visitante@example.org")
                    button("Confirmar cambio").click()
                    expect(team_message("Vuelve a verificar tu cuenta con Google")).to_be_visible()
                    button("Verificar con Google").click()
                    button("Continuar con Google").click()
                    button("Confirmar cambio").click()
                    expect(team_message("Pendiente de vincular")).to_be_visible()
                    case("ADM-14 autoriza tras reautenticar")
                    button("Cerrar sesión").click()
                    expect(button("Cerrar sesión")).to_have_count(0)

                    open_admin()
                    page.evaluate("window.__testAccount = 'visitante'")
                    button("Continuar con Google").click()
                    active_session()
                    button("Administradores").click()
                    revoke = button("Revocar acceso")
                    expect(revoke).to_have_count(2)
                    revoke.last.click()
                    expect(team_message(MAIL)).to_be_visible()
                    enter("Motivo de revocación", "Cambio de encargado de prueba")
                    button("Confirmar cambio").click()
                    expect(team_message("Acceso revocado.")).to_be_visible()
                    expect(team_message("Último administrador activo")).to_be_visible()
                    expect(button("Revocar acceso")).to_be_disabled()
                    case("ADM-14 segunda cuenta revoca y queda protegida como último acceso")

                    button("Historial").click()
                    enter("Acción", "admin_revocado")
                    button("Filtrar historial").click()
                    expect(team_message("Cambio de encargado de prueba")).to_be_visible()
                    page.screenshot(path=str(output / "web-historial-adm14.png"))
                    case("ADM-14 consulta el historial de acceso con filtro")
                    button("Cerrar sesión").click()
                    expect(button("Cerrar sesión")).to_have_count(0)

                    open_admin()
                    page.evaluate("window.__testAccount = 'admin'")
                    button("Continuar con Google").click()
                    expect(
                        team_message("Tu cuenta no tiene acceso administrativo.")
                    ).to_be_visible()
                    expect(button("Historial")).to_have_count(0)
                    case("ADM-14 cuenta revocada vuelve a recibir acceso denegado")
                    assert any(
                        r["path"].endswith("/sesion/reauth") and r["status"] == 200
                        for r in requests
                    )
                    assert not errors, errors
                    assert any(
                        r["path"].endswith("/sesion/google") and r["status"] == 403
                        for r in requests
                    )
                    assert any(
                        r["path"].endswith("/sesion/google") and r["status"] == 200
                        for r in requests
                    )
                    report["peticiones"] = requests
                    report["apto"] = True
                finally:
                    report["peticiones"] = requests
                    (output / "semantica.json").write_text(
                        json.dumps(
                            page.locator("flt-semantics").evaluate_all(
                                "els => els.map(e => ({role:e.getAttribute('role'),"
                                "label:e.getAttribute('aria-label')}))"
                            ),
                            ensure_ascii=False,
                            indent=2,
                        )
                    )
                    page.screenshot(path=str(output / "ultima-pantalla.png"))
                    (output / "resultado.json").write_text(
                        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
                    )
                    browser.close()
        finally:
            identidad.id_token._fetch_certs = original_fetch
    print(json.dumps({"apto": report["apto"], "casos": len(report["casos"]), "google_real": False}))


if __name__ == "__main__":
    main()

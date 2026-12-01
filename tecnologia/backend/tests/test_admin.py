import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Barrier

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from google.auth import crypt, jwt
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from willakuy_backend.admin import identidad, sesiones
from willakuy_backend.admin.rutas import COOKIE_DESAFIO, COOKIE_SESION, PREFIJO, crear_router
from willakuy_backend.api import create_app
from willakuy_backend.config import Settings

from tecnologia.infra.testing import temporary_databases

ORIGEN = "https://willakuy.test"
CLIENTE = "sintetico.apps.googleusercontent.com"
PRIMER_CORREO = "willakuy-pruebas-01@gmail.com"
SEGUNDO_CORREO = "willakuy-pruebas-02@gmail.com"


def test_google_verifica_firma_audiencia_emisor_expiracion_y_nonce(monkeypatch):
    clave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    publica = clave.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    monkeypatch.setattr(identidad.id_token, "_fetch_certs", lambda *_: {"sintetica": publica})
    firmante = crypt.RSASigner(clave, "sintetica")
    ahora = int(datetime.now(UTC).timestamp())
    datos = {
        "iss": "https://accounts.google.com",
        "aud": CLIENTE,
        "iat": ahora - 60,
        "exp": ahora + 60,
        "sub": "sub-sintetico-1",
        "nonce": "nonce-sintetico",
        "email": PRIMER_CORREO,
        "email_verified": True,
    }

    def verificar(cambios, firma=firmante):
        return identidad.verificar(
            jwt.encode(firma, datos | cambios).decode(), CLIENTE, "nonce-sintetico"
        )

    assert verificar({}).sub == "sub-sintetico-1"
    assert verificar({"email": "persona@example.org", "hd": "example.org"}).correo == (
        "persona@example.org"
    )
    for cambios in (
        {"aud": "otro"},
        {"iss": "issuer-sintetico"},
        {"exp": ahora - 1},
        {"nonce": "nonce-distinto"},
        {"email": "persona@example.org"},
        {"email": "persona@example.org", "hd": "example.net"},
        {"email_verified": False},
    ):
        with pytest.raises(identidad.CredencialInvalida):
            verificar(cambios)
    otra_clave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    with pytest.raises(identidad.CredencialInvalida):
        verificar({}, crypt.RSASigner(otra_clave, "sintetica"))


def test_portal_conserva_rutas_y_altas_admin_desactivadas_por_defecto(client):
    assert client.get(f"{PREFIJO}/sesion").status_code == 404
    with pytest.raises(ValueError, match="origen HTTPS"):
        Settings(
            "postgresql+psycopg://demo@127.0.0.1/test",
            admin_google_cliente=CLIENTE,
            admin_origen="http://willakuy.test",
        )


@pytest.fixture(scope="module")
def almacen_admin():
    backend = Path(__file__).resolve().parents[1]
    with temporary_databases("admin") as urls:
        url = urls["admin"]
        comando = [sys.executable, "-m", "alembic", "upgrade"]
        entorno = os.environ | {"DATABASE_URL": url}
        subprocess.run([*comando, "0006_avisos_publicacion"], cwd=backend, env=entorno, check=True)
        engine = create_engine(url)
        try:
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "INSERT INTO instalacion (id, credencial_hash) VALUES "
                        "(gen_random_uuid(), decode(repeat('ab', 32), 'hex'))"
                    )
                )
            subprocess.run([*comando, "head"], cwd=backend, env=entorno, check=True)
            with engine.connect() as conn:
                assert conn.scalar(text("SELECT count(*) FROM instalacion")) == 1
            yield engine, url
        finally:
            engine.dispose()


@pytest.fixture
def navegador(almacen_admin, monkeypatch):
    engine, url = almacen_admin
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE admin_sesion, admin_desafio, admin_acceso, admin_historial"))

    def comprobar(credential, audiencia, nonce):
        assert audiencia == CLIENTE and nonce
        if credential == "credencial-invalida":
            raise identidad.CredencialInvalida
        if credential == "google-indisponible":
            raise identidad.GoogleNoDisponible
        sub, correo = credential.split("|", 1)
        return identidad.IdentidadGoogle(sub, correo)

    monkeypatch.setattr("willakuy_backend.api.crear_router_admin", lambda: crear_router(comprobar))
    app = create_app(Settings(url, admin_google_cliente=CLIENTE, admin_origen=ORIGEN))
    with TestClient(app, base_url=ORIGEN) as browser:
        yield browser, engine


def acceso(browser, sub, correo, ruta="/sesion/google"):
    desafio = browser.get(f"{PREFIJO}/sesion/desafio")
    assert desafio.status_code == 200, desafio.text
    return completar(browser, f"{sub}|{correo}", desafio.json(), ruta)


def completar(browser, credential, desafio, ruta="/sesion/google", origen=ORIGEN):
    return browser.post(
        PREFIJO + ruta,
        json={"credential": credential, "desafio_id": desafio["desafio_id"]},
        headers={"Origin": origen, "X-CSRF-Token": desafio["csrf_token"]},
    )


def inicializar(engine):
    with Session(engine) as db, db.begin():
        assert sesiones.bootstrap(db, PRIMER_CORREO, datetime.now(UTC))
        assert sesiones.bootstrap(db, SEGUNDO_CORREO, datetime.now(UTC)) is None


def cabeceras(sesion):
    return {"Origin": ORIGEN, "X-CSRF-Token": sesion.json()["csrf_token"]}


@pytest.mark.postgres
def test_sesion_cookie_csrf_desafio_de_un_solo_uso_y_acceso_local(navegador):
    browser, engine = navegador
    assert (
        browser.get(PREFIJO + "/sesion", headers={"Authorization": "Bearer sintetico"}).status_code
        == 401
    )
    assert acceso(browser, "primero", PRIMER_CORREO).status_code == 403
    inicializar(engine)
    with TestClient(create_app(browser.app.state.settings), base_url=ORIGEN) as otro:
        assert acceso(otro, "segundo", SEGUNDO_CORREO).status_code == 403
    for credential, status in (("credencial-invalida", 401), ("google-indisponible", 503)):
        desafio = browser.get(PREFIJO + "/sesion/desafio").json()
        assert completar(browser, credential, desafio).status_code == status
    emitido = browser.get(PREFIJO + "/sesion/desafio")
    for parte in ("HttpOnly", "Secure", "SameSite=strict", "Path=/api/v1/admin"):
        assert parte in emitido.headers["set-cookie"]
    desafio = emitido.json()
    secreto_desafio = browser.cookies.get(COOKIE_DESAFIO)
    credencial = f"primero|{PRIMER_CORREO}"
    assert completar(browser, credencial, desafio, origen="https://otro.test").status_code == 403
    sesion = completar(browser, credencial, desafio)
    assert sesion.status_code == 200, sesion.text
    assert sesion.headers["cache-control"] == "no-store"
    assert "HttpOnly" in sesion.headers["set-cookie"]
    browser.cookies.set(COOKIE_DESAFIO, secreto_desafio, path=PREFIJO)
    assert completar(browser, credencial, desafio).status_code == 401
    assert browser.post(PREFIJO + "/sesion/cerrar", headers={"Origin": ORIGEN}).status_code == 403
    assert browser.post(PREFIJO + "/sesion/cerrar", headers=cabeceras(sesion)).status_code == 204
    assert browser.get(PREFIJO + "/sesion").status_code == 401


@pytest.mark.postgres
def test_sesion_expira_por_inactividad_y_plazo_absoluto(navegador):
    browser, engine = navegador
    inicializar(engine)
    for campo, plazo in (
        ("actividad_en", timedelta(minutes=31)),
        ("creada_en", timedelta(hours=9)),
    ):
        assert acceso(browser, "primero", PRIMER_CORREO).status_code == 200
        secreto = sesiones.huella(browser.cookies.get(COOKIE_SESION))
        with engine.begin() as conn:
            conn.execute(
                text(f"UPDATE admin_sesion SET {campo} = :antes WHERE secreto_hash = :id"),
                {"antes": datetime.now(UTC) - plazo, "id": secreto},
            )
        assert browser.get(PREFIJO + "/sesion").json()["codigo"] == "sesion_vencida"


@pytest.mark.postgres
def test_delegacion_auditoria_y_revocaciones_simultaneas(navegador):
    browser, engine = navegador
    inicializar(engine)
    primero = acceso(browser, "primero", PRIMER_CORREO)
    assert primero.status_code == 200
    autorizaciones = PREFIJO + "/administradores/autorizaciones"
    motivo = {"confirmar": True, "motivo": "Prueba sintética"}
    solicitud = {"correo": SEGUNDO_CORREO, "confirmar": True}
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE admin_sesion SET reautenticada_en = now() - interval '6 minutes'")
        )
    vencida = browser.post(autorizaciones, json=solicitud, headers=cabeceras(primero))
    assert vencida.status_code == 403
    assert vencida.json()["codigo"] == "reautenticacion_requerida"
    assert acceso(browser, "segundo", SEGUNDO_CORREO, "/sesion/reauth").status_code == 403
    primero = acceso(browser, "primero", PRIMER_CORREO, "/sesion/reauth")
    assert primero.status_code == 200
    primero_id = primero.json()["administrador_id"]
    propio = PREFIJO + f"/administradores/{primero_id}/revocacion"
    assert browser.post(propio, json=motivo, headers=cabeceras(primero)).status_code == 409
    pendiente = browser.post(autorizaciones, json=solicitud, headers=cabeceras(primero))
    assert pendiente.status_code == 201, pendiente.text
    assert (
        browser.post(autorizaciones, json=solicitud, headers=cabeceras(primero)).status_code == 409
    )
    cancelar = f"{autorizaciones}/{pendiente.json()['id']}"
    assert browser.delete(cancelar, headers=cabeceras(primero)).status_code == 422
    assert (
        browser.delete(cancelar, headers={**cabeceras(primero), "X-Confirmar": "true"}).status_code
        == 204
    )
    assert (
        browser.post(autorizaciones, json=solicitud, headers=cabeceras(primero)).status_code == 201
    )
    listado = browser.get(PREFIJO + "/administradores")
    assert [item["estado"] for item in listado.json()["items"]] == ["activo", "pendiente"]

    with TestClient(create_app(browser.app.state.settings), base_url=ORIGEN) as otro:
        segundo = acceso(otro, "segundo", SEGUNDO_CORREO)
        assert segundo.status_code == 200, segundo.text
        segundo_id = segundo.json()["administrador_id"]
        barrera = Barrier(2)

        def revocar(cliente, sesion, objetivo):
            barrera.wait(timeout=5)
            return cliente.post(
                PREFIJO + f"/administradores/{objetivo}/revocacion",
                json=motivo,
                headers=cabeceras(sesion),
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            a = pool.submit(revocar, browser, primero, segundo_id)
            b = pool.submit(revocar, otro, segundo, primero_id)
            assert sorted([a.result(10).status_code, b.result(10).status_code]) == [204, 401]
        respuestas = [(n, n.get(PREFIJO + "/sesion").status_code) for n in (browser, otro)]
        assert sorted(status for _, status in respuestas) == [200, 401]
        activo = next(n for n, status in respuestas if status == 200)
        auditoria = activo.get(PREFIJO + "/historial", params={"accion": "admin_revocado"})
        assert auditoria.status_code == 200, auditoria.text
        assert auditoria.json()["total"] == 1
        assert auditoria.json()["items"][0]["motivo"] == "Prueba sintética"
        vacia = activo.get(PREFIJO + "/historial", params={"accion": "admin_revocado", "pagina": 8})
        assert vacia.json() == {"pagina": 8, "tamano": 20, "items": [], "total": 1}

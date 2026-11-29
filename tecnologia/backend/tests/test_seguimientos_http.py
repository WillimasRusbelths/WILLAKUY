"""Contrato HTTP de instalaciones y seguimientos sin PostgreSQL (tarea 3.1)."""

import pytest

SEGUIMIENTO = "/api/v1/seguimientos/documento/pub-cronograma"
CREDENCIAL_VALIDA = "A" * 43


def comprobar_error(response, status, codigo, assert_schema):
    assert response.status_code == status
    assert_schema(response.json(), "Error")
    assert response.json()["codigo"] == codigo
    assert response.json()["id_solicitud"] == response.headers["X-Request-ID"]


@pytest.mark.parametrize(
    "metodo,ruta",
    [
        ("get", "/api/v1/seguimientos"),
        ("put", SEGUIMIENTO),
        ("delete", SEGUIMIENTO),
    ],
)
@pytest.mark.parametrize(
    "cabeceras",
    [
        {},
        {"Authorization": "Bearer"},
        {"Authorization": "Basic " + CREDENCIAL_VALIDA},
        {"Authorization": "Bearer corta"},
        {"Authorization": "Bearer " + "A" * 42 + "="},
    ],
)
def test_sin_credencial_valida_responde_401_sin_consultar_db(
    client, assert_schema, metodo, ruta, cabeceras
):
    # La DB del fixture es inaccesible: un 401 demuestra que el formato se
    # rechaza antes de consultar el almacenamiento.
    response = client.request(metodo, ruta, headers=cabeceras)
    comprobar_error(response, 401, "CREDENCIAL_INVALIDA", assert_schema)
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_cookie_mal_formada_tambien_es_401(client, assert_schema):
    client.cookies.set("willakuy_instalacion", "no-es-una-credencial")
    response = client.get("/api/v1/seguimientos")
    comprobar_error(response, 401, "CREDENCIAL_INVALIDA", assert_schema)


def test_credencial_bien_formada_sin_db_es_503(client, assert_schema):
    response = client.get(
        "/api/v1/seguimientos", headers={"Authorization": "Bearer " + CREDENCIAL_VALIDA}
    )
    comprobar_error(response, 503, "SERVICIO_NO_DISPONIBLE", assert_schema)
    assert CREDENCIAL_VALIDA not in response.text


@pytest.mark.parametrize(
    "cuerpo,params",
    [
        (None, {}),
        ({}, {}),
        ({"transporte": "url"}, {}),
        ({"transporte": "cabecera", "extra": 1}, {}),
        ({"transporte": "cabecera"}, {"credencial": "x"}),
    ],
)
def test_registro_invalido_es_422(client, assert_schema, cuerpo, params):
    response = client.post("/api/v1/instalaciones", json=cuerpo, params=params)
    comprobar_error(response, 422, "ENTRADA_INVALIDA", assert_schema)


def test_registro_sin_db_es_503(client, assert_schema):
    response = client.post("/api/v1/instalaciones", json={"transporte": "cabecera"})
    comprobar_error(response, 503, "SERVICIO_NO_DISPONIBLE", assert_schema)
    assert "set-cookie" not in response.headers


def test_ejemplo_de_credencial_respeta_el_formato(contrato, assert_schema):
    ejemplos = contrato["paths"]["/api/v1/instalaciones"]["post"]["responses"]["201"]["content"][
        "application/json"
    ]["examples"]
    for ejemplo in ejemplos.values():
        assert_schema(ejemplo["value"], "Instalacion")
    with pytest.raises(Exception):
        assert_schema({"transporte": "cookie", "credencial": CREDENCIAL_VALIDA}, "Instalacion")
    with pytest.raises(Exception):
        assert_schema({"transporte": "cabecera"}, "Instalacion")


def test_cors_admite_put_delete_y_authorization(contrato):
    from fastapi.testclient import TestClient
    from willakuy_backend.api import create_app
    from willakuy_backend.config import Settings

    settings = Settings(
        "postgresql+psycopg://demo:secreto-test@127.0.0.1:1/test",
        cors_origins=("http://localhost:9000",),
    )
    with TestClient(create_app(settings)) as cliente:
        for origen, esperado in [("http://localhost:9000", 200), ("https://example.org", 400)]:
            response = cliente.options(
                SEGUIMIENTO,
                headers={
                    "Origin": origen,
                    "Access-Control-Request-Method": "PUT",
                    "Access-Control-Request-Headers": "authorization",
                },
            )
            assert response.status_code == esperado
        assert response.headers.get("access-control-allow-credentials") is None


@pytest.mark.parametrize(
    "metodo,ruta", [("get", "/api/v1/avisos"), ("put", "/api/v1/avisos/1/lectura")]
)
def test_avisos_exigen_credencial(client, assert_schema, metodo, ruta):
    response = client.request(metodo, ruta)
    comprobar_error(response, 401, "CREDENCIAL_INVALIDA", assert_schema)


@pytest.mark.parametrize(
    "metodo,ruta",
    [
        ("get", "/api/v1/avisos?pagina=0"),
        ("get", "/api/v1/avisos?pagina=1&pagina=2"),
        ("put", "/api/v1/avisos/0/lectura"),
        ("put", "/api/v1/avisos/uno/lectura"),
        ("put", "/api/v1/avisos/1/lectura?x=1"),
    ],
)
def test_avisos_rechazan_entrada_invalida(app, assert_schema, metodo, ruta):
    from uuid import uuid4

    from fastapi.testclient import TestClient
    from willakuy_backend.api import instalacion_actual

    # Sustituye solo la autenticación para comprobar la validación sin PostgreSQL.
    app.dependency_overrides[instalacion_actual] = lambda: uuid4()
    with TestClient(app, raise_server_exceptions=False) as cliente:
        response = cliente.request(metodo, ruta)
    comprobar_error(response, 422, "ENTRADA_INVALIDA", assert_schema)

"""Contrato HTTP del asistente con proveedores controlados solo en pruebas."""

import pytest
from fastapi.testclient import TestClient
from willakuy_backend.api import create_app
from willakuy_backend.config import Settings

RUTA = "/api/v1/asistente/plazas"


@pytest.mark.parametrize(
    "body,sufijo",
    [
        ({}, ""),
        ({"consulta": 12}, ""),
        ({"consulta": " \n\t "}, ""),
        ({"consulta": "a" * 501}, ""),
        ({"consulta": "plazas vigentes", "ugel": "A"}, ""),
        ({"consulta": "plazas vigentes"}, "?ugel=A"),
    ],
)
def test_valida_antes_del_servicio(app, client, body, sufijo, monkeypatch):
    async def inesperada(_consulta):
        pytest.fail("Una solicitud inválida llegó al servicio")

    monkeypatch.setattr(app.state.asistente_plazas, "consultar", inesperada)
    response = client.post(RUTA + sufijo, json=body)
    assert response.status_code == 422
    assert response.json()["codigo"] == "ENTRADA_INVALIDA"
    assert response.json()["id_solicitud"] == response.headers["X-Request-ID"]


def test_fuera_de_alcance_y_herramienta_apagada(monkeypatch, app, assert_schema):
    monkeypatch.delenv("ASISTENTE_SQL_HABILITADO", raising=False)
    with TestClient(app) as client:
        fuera = client.post(RUTA, json={"consulta": "  " + "á" * 500 + "  "})
        assert fuera.status_code == 200
        assert fuera.json() == {"consulta": "á" * 500, "estado": "no_soportada"}
        assert_schema(fuera.json(), "RespuestaAsistentePlazas")
        apagada = client.post(RUTA, json={"consulta": "plazas vigentes"})
        assert apagada.status_code == 503
        assert apagada.json()["codigo"] == "HERRAMIENTA_DESHABILITADA"
        assert apagada.json()["id_solicitud"] == apagada.headers["X-Request-ID"]


def test_error_inesperado_no_publica_excepcion(app, client, monkeypatch):
    async def fallar(_consulta):
        raise RuntimeError("dato interno sintético")

    monkeypatch.setattr(app.state.asistente_plazas, "consultar", fallar)
    response = client.post(RUTA, json={"consulta": "plazas vigentes"})
    assert response.status_code == 500
    assert response.json() == {
        "codigo": "ERROR_INTERNO",
        "mensaje": "No se pudo procesar la solicitud.",
        "id_solicitud": response.headers["X-Request-ID"],
    }


def test_cors_post_solo_para_origen_configurado():
    app = create_app(
        Settings(
            "postgresql+psycopg://demo:test@127.0.0.1:1/test",
            cors_origins=("http://localhost:9000",),
        )
    )
    with TestClient(app) as client:
        for origin, esperado in [("http://localhost:9000", 200), ("https://example.org", 400)]:
            response = client.options(
                RUTA,
                headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "content-type",
                },
            )
            assert response.status_code == esperado
            if esperado == 200:
                assert response.headers["Access-Control-Allow-Origin"] == origin
            else:
                assert "Access-Control-Allow-Origin" not in response.headers

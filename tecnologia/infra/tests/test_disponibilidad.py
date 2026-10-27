"""Guarda operativa con HTTP/tiempo controlados; integración real en aceptación."""

import json
from types import SimpleNamespace

import httpx
import pytest

from tecnologia.infra import acceptance


@pytest.fixture
def entorno(monkeypatch):
    reloj = SimpleNamespace(segundos=0.0)
    monkeypatch.setattr(acceptance.time, "monotonic", lambda: reloj.segundos)

    def dormir(segundos):
        assert segundos >= 0
        reloj.segundos += segundos

    monkeypatch.setattr(acceptance.time, "sleep", dormir)
    cliente_real = httpx.Client
    requests = []

    def configurar(responder):
        def handler(request):
            requests.append(request)
            return responder(request)

        monkeypatch.setattr(
            acceptance.httpx,
            "Client",
            lambda: cliente_real(transport=httpx.MockTransport(handler)),
        )

    return reloj, requests, configurar


def test_espera_503_y_transporte_sin_buscar_y_registra_evidencia(entorno, tmp_path):
    reloj, requests, configurar = entorno
    respuestas = iter([503, "conexion", "timeout", 200])

    def responder(request):
        estado = next(respuestas)
        if estado == "conexion":
            raise httpx.ConnectError("clave-SINTETICA-privada", request=request)
        if estado == "timeout":
            raise httpx.ReadTimeout("clave-SINTETICA-privada", request=request)
        return httpx.Response(estado, json={"estado": "disponible"})

    configurar(responder)
    path = tmp_path / "disponibilidad.json"
    resultado = acceptance.esperar_documental(
        SimpleNamespace(pid=123, poll=lambda: None), "http://api.test", 2, evidencia=path
    )
    assert resultado["resultado"] == "disponible" and resultado["pid"] == 123
    assert resultado["intentos"] == 4 and resultado["limite_segundos"] == 2
    assert resultado["espera_disponibilidad_ms"] == pytest.approx(600)
    assert json.loads(path.read_text()) == resultado
    assert "clave-SINTETICA" not in path.read_text()
    assert {r.method for r in requests} == {"GET"}
    assert {str(r.url) for r in requests} == {"http://api.test/api/v1/documentos/disponibilidad"}
    assert requests[0].extensions["timeout"]["read"] == 2
    assert reloj.segundos < 2


def test_503_persistente_falla_al_limite_sin_exponer_respuesta(entorno, tmp_path):
    reloj, requests, configurar = entorno
    configurar(lambda _: httpx.Response(503, text="secreto-SINTETICO"))
    path = tmp_path / "fallo.json"
    with pytest.raises(RuntimeError, match="agotó") as exc:
        acceptance.esperar_documental(
            SimpleNamespace(pid=9, poll=lambda: None), "http://api.test", 0.3, evidencia=path
        )
    assert reloj.segundos == pytest.approx(0.3) and len(requests) == 2
    assert requests[-1].extensions["timeout"]["read"] == pytest.approx(0.1)
    assert json.loads(path.read_text())["resultado"] == "fallido"
    assert "secreto" not in str(exc.value) + path.read_text()


def test_proceso_terminado_no_hace_http(entorno):
    _, requests, configurar = entorno
    configurar(lambda _: pytest.fail("No debe consultar un proceso terminado"))
    with pytest.raises(RuntimeError, match="API terminó"):
        acceptance.esperar_documental(SimpleNamespace(pid=9, poll=lambda: 1), "http://api.test", 1)
    assert requests == []


@pytest.mark.parametrize("estado", [302, 404, 422, 500])
def test_estado_http_inesperado_no_se_reintenta(entorno, estado):
    _, requests, configurar = entorno
    configurar(lambda _: httpx.Response(estado, text="secreto-SINTETICO"))
    with pytest.raises(RuntimeError, match="HTTP inesperado") as exc:
        acceptance.esperar_documental(
            SimpleNamespace(pid=9, poll=lambda: None), "http://api.test", 1
        )
    assert len(requests) == 1 and "secreto" not in str(exc.value)


@pytest.mark.parametrize("texto", ["{}", '{"estado":"preparando"}', "secreto-SINTETICO"])
def test_200_incompatible_no_acredita_disponibilidad(entorno, texto):
    _, requests, configurar = entorno
    configurar(lambda _: httpx.Response(200, text=texto))
    with pytest.raises(RuntimeError, match="incompatible") as exc:
        acceptance.esperar_documental(
            SimpleNamespace(pid=9, poll=lambda: None), "http://api.test", 1
        )
    assert len(requests) == 1 and "secreto" not in str(exc.value)


def test_200_que_llega_fuera_del_limite_no_es_exito(entorno):
    reloj, _, configurar = entorno

    def tardar(_):
        reloj.segundos = 2
        return httpx.Response(200, json={"estado": "disponible"})

    configurar(tardar)
    with pytest.raises(RuntimeError, match="agotó"):
        acceptance.esperar_documental(
            SimpleNamespace(pid=9, poll=lambda: None), "http://api.test", 1
        )


@pytest.mark.parametrize("limite", [0, -1, float("nan"), float("inf")])
def test_limite_invalido_rechazado_antes_de_http(entorno, limite):
    _, requests, _ = entorno
    with pytest.raises(ValueError, match="finito"):
        acceptance.esperar_documental(
            SimpleNamespace(pid=9, poll=lambda: None), "http://api.test", limite
        )
    assert requests == []

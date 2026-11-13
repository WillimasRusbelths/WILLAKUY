"""Modo controlado con el proveedor falso y una API doble que sigue el contrato D2."""

import json
import threading

import httpx
import pytest

from tecnologia.infra import acceptance_controlado as ctl
from tecnologia.infra.acceptance_generacion import API_BACKEND, resumir
from tecnologia.infra.tests.proveedor_llm_falso import ProveedorFalso

NOMBRES = [nombre for nombre, _ in ctl.ESCENARIOS]


def preparar_raiz(tmp_path, *, con_ruta):
    api = tmp_path / API_BACKEND
    api.parent.mkdir(parents=True)
    api.write_text('@router.post("/documentos/responder")' if con_ruta else "sin ruta nueva")
    return tmp_path


def estados(escenarios):
    return {item["nombre"]: item["estado"] for item in escenarios}


def api_doble(proveedor):
    cupo = threading.Lock()

    def error(estado, codigo):
        cuerpo = {"codigo": codigo, "mensaje": "fijo", "id_solicitud": "r-1", "fuentes": []}
        return httpx.Response(estado, json=cuerpo)

    def handler(request):
        if request.url.path in ("/api/v1/salud", "/api/v1/plazas"):
            return httpx.Response(200, json={})
        consulta = json.loads(request.content)["consulta"].strip()
        if not consulta or len(consulta) > 500:
            return httpx.Response(422, json={"codigo": "ENTRADA_INVALIDA", "mensaje": "x"})
        if not cupo.acquire(blocking=False):
            return error(429, "GENERACION_OCUPADA")
        try:
            try:
                respuesta = httpx.post(
                    proveedor.url + "/api/chat", json={}, timeout=1.5, trust_env=False
                )
                json.loads(respuesta.json()["message"]["content"])
            except httpx.ReadTimeout:
                return error(504, "GENERACION_AGOTADA")
            except (httpx.HTTPError, ValueError, KeyError):
                return error(503, "GENERACION_NO_DISPONIBLE")
            return httpx.Response(200, json={"estado": "sin_evidencia"})
        finally:
            cupo.release()

    return handler


def cliente_con(handler):
    return httpx.Client(base_url="http://api.test", transport=httpx.MockTransport(handler))


def test_proveedor_cambia_de_modo_y_se_reinicia_en_el_mismo_puerto():
    with ProveedorFalso() as proveedor:
        puerto = proveedor.puerto
        respuesta = httpx.post(proveedor.url + "/api/chat", json={}, timeout=2, trust_env=False)
        assert respuesta.status_code == 200
        assert "no es json" in respuesta.json()["message"]["content"]
        proveedor.modo = "error_500"
        assert (
            httpx.post(proveedor.url + "/api/chat", json={}, timeout=2, trust_env=False).status_code
            == 500
        )
        assert len(proveedor.solicitudes) == 2
        proveedor.detener()
        with pytest.raises(httpx.TransportError):
            httpx.post(proveedor.url + "/api/chat", json={}, timeout=2, trust_env=False)
        proveedor.iniciar()
        assert proveedor.puerto == puerto
        assert (
            httpx.get(proveedor.url + "/api/version", timeout=2, trust_env=False).status_code == 200
        )


def test_escenarios_aprueban_con_api_conforme_al_contrato(tmp_path):
    with ProveedorFalso() as proveedor:
        previos, escenarios = ctl.ejecutar_controlado(
            "http://api.test",
            proveedor,
            raiz=preparar_raiz(tmp_path, con_ruta=True),
            cliente=cliente_con(api_doble(proveedor)),
        )
    resultado = estados(escenarios)
    assert {n: resultado[n] for n in NOMBRES} == dict.fromkeys(NOMBRES, "aprobado")
    assert resultado["respondida_con_citas_200"] == "bloqueado"
    assert resultado["recuperacion_del_proveedor"] == "bloqueado"
    assert resumir(previos + escenarios)["apto"] is False


def test_api_inalcanzable_bloquea_todo_sin_llamar_al_proveedor(tmp_path):
    def handler(request):
        raise httpx.ConnectError("clave-SINTETICA-privada", request=request)

    with ProveedorFalso() as proveedor:
        previos, escenarios = ctl.ejecutar_controlado(
            "http://api.test",
            proveedor,
            raiz=preparar_raiz(tmp_path, con_ruta=True),
            cliente=cliente_con(handler),
        )
        assert proveedor.solicitudes == []
    assert estados(previos)["api_disponible"] == "fallido"
    assert all(item["estado"] == "bloqueado" for item in escenarios)
    assert "clave-SINTETICA" not in str(previos + escenarios)


def test_ruta_ausente_bloquea_todos_los_escenarios(tmp_path):
    with ProveedorFalso() as proveedor:
        previos, escenarios = ctl.ejecutar_controlado(
            "http://api.test",
            proveedor,
            raiz=preparar_raiz(tmp_path, con_ruta=False),
            cliente=cliente_con(api_doble(proveedor)),
        )
        assert proveedor.solicitudes == []
    assert estados(previos)["ruta_responder"] == "bloqueado"
    assert all(item["estado"] == "bloqueado" for item in escenarios)


def test_api_que_no_cumple_el_contrato_falla_y_el_proveedor_queda_activo(tmp_path):
    def siempre_200(request):
        return httpx.Response(200, json={"estado": "sin_evidencia"})

    with ProveedorFalso() as proveedor:
        _, escenarios = ctl.ejecutar_controlado(
            "http://api.test",
            proveedor,
            raiz=preparar_raiz(tmp_path, con_ruta=True),
            cliente=cliente_con(siempre_200),
        )
        resultado = estados(escenarios)
        assert all(resultado[nombre] == "fallido" for nombre in NOMBRES)
        assert (
            httpx.get(proveedor.url + "/api/version", timeout=2, trust_env=False).status_code == 200
        )

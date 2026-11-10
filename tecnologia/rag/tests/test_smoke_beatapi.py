"""Opción `--caso` del ejecutor de prueba real, con proveedor SIMULADO (httpx.MockTransport).

No hay llamadas de red ni claves reales: la clave es sintética y vive solo en estos tests.
"""

import json

import httpx
import pytest
from willakuy_rag.llm.cliente import ClienteChatCompletions

from . import smoke_beatapi as smoke

CLAVE = "clave-sintetica-solo-tests-0123456789"
NEGATIVO, POSITIVO = "negativo-correo", "positivo-formulario"


def completion(propuesta):
    return {
        "id": "cmpl-simulado",
        "model": "modelo-simulado",
        "created": 1,
        "choices": [{"message": {"content": json.dumps(propuesta)}, "finish_reason": "stop"}],
        "usage": {
            "prompt_tokens": 10,
            "completion_tokens": 5,
            "total_tokens": 15,
            "completion_tokens_details": {"reasoning_tokens": 2},
        },
    }


class Proveedor:
    """Registra las peticiones; responde según la pregunta o con un estado fijo."""

    def __init__(self, estado=200):
        self.peticiones, self._estado = [], estado

    def __call__(self, request):
        self.peticiones.append(request)
        if self._estado != 200:
            return httpx.Response(self._estado, json={"error": "simulado"})
        # "correo" solo aparece en la pregunta negativa; los fragmentos sintéticos no lo traen.
        if b"correo" in request.content:
            propuesta = {"sin_evidencia": True, "afirmaciones": []}
        else:
            propuesta = {
                "sin_evidencia": False,
                "afirmaciones": [{"texto": "Se requiere el formulario DEMO-A.", "citas": ["F2"]}],
            }
        return httpx.Response(200, json=completion(propuesta))


@pytest.fixture
def entorno(monkeypatch, tmp_path):
    monkeypatch.setenv(smoke.VARIABLE_CLAVE, CLAVE)

    def preparar(proveedor):
        transporte = httpx.MockTransport(proveedor)

        def cliente_simulado(**kwargs):
            # El transporte simulado se impone siempre: ningún test debe salir a la red.
            return ClienteChatCompletions(**{**kwargs, "transporte": transporte})

        monkeypatch.setattr(smoke, "ClienteChatCompletions", cliente_simulado)
        return tmp_path / "informe.json"

    return preparar


def correr(argumentos, salida):
    # pausa 0: los tests no esperan. La pausa real entre casos es solo del uso con BeatAPI.
    codigo = smoke.main([*argumentos, "--pausa", "0", "--salida", str(salida)])
    informe = json.loads(salida.read_text(encoding="utf-8")) if salida.exists() else None
    return codigo, informe


def test_caso_negativo_solo_hace_una_llamada_y_un_registro(entorno):
    proveedor = Proveedor()
    codigo, informe = correr(["--caso", NEGATIVO], entorno(proveedor))
    assert codigo == 0 and len(proveedor.peticiones) == 1
    assert informe["casos_solicitados"] == [NEGATIVO]
    assert informe["reintentos_automaticos"] == 0
    (registro,) = informe["casos"]
    assert registro["id"] == NEGATIVO and registro["resultado"] == "sin_evidencia"
    assert registro["llamadas_al_proveedor"] == 1 and registro["finish_reason"] == "stop"
    assert registro["tokens"]["total_tokens"] == 15 and registro["afirmaciones"] == []
    assert registro["cumple_estructura_esperada"] is True


def test_sin_opcion_se_ejecutan_los_dos_casos_en_orden(entorno):
    proveedor = Proveedor()
    codigo, informe = correr([], entorno(proveedor))
    assert codigo == 0 and len(proveedor.peticiones) == 2
    assert informe["casos_solicitados"] == "todos"
    assert [c["id"] for c in informe["casos"]] == [POSITIVO, NEGATIVO]


def test_caso_repetible_conserva_el_orden_del_catalogo(entorno):
    codigo, informe = correr(["--caso", NEGATIVO, "--caso", POSITIVO], entorno(Proveedor()))
    assert codigo == 0
    assert [c["id"] for c in informe["casos"]] == [POSITIVO, NEGATIVO]


def test_caso_desconocido_se_rechaza_sin_llamar_al_proveedor(entorno, capsys):
    proveedor = Proveedor()
    with pytest.raises(SystemExit) as salida:
        correr(["--caso", "inexistente"], entorno(proveedor))
    assert salida.value.code == 2 and not proveedor.peticiones
    assert "inexistente" in capsys.readouterr().err


def test_un_429_se_registra_como_resultado_y_no_se_reintenta(entorno):
    proveedor = Proveedor(estado=429)
    codigo, informe = correr(["--caso", NEGATIVO], entorno(proveedor))
    assert codigo == 1 and len(proveedor.peticiones) == 1
    (registro,) = informe["casos"]
    assert registro["resultado"] == "error" and registro["motivo"] == "proveedor_limitado"
    assert registro["llamadas_al_proveedor"] == 1
    assert registro["cumple_estructura_esperada"] is False


def test_un_429_en_el_primero_deja_el_segundo_sin_ejecutar(entorno):
    proveedor = Proveedor(estado=429)
    codigo, informe = correr([], entorno(proveedor))
    assert codigo == 1 and len(proveedor.peticiones) == 1
    assert [c["resultado"] for c in informe["casos"]] == ["error", "no_ejecutado"]


def test_la_clave_no_aparece_en_el_informe(entorno):
    salida = entorno(Proveedor())
    correr(["--caso", NEGATIVO], salida)
    assert CLAVE not in salida.read_text(encoding="utf-8")


def test_un_informe_existente_no_se_sobrescribe(entorno):
    proveedor = Proveedor()
    salida = entorno(proveedor)
    salida.write_text("evidencia previa", encoding="utf-8")
    codigo = smoke.main(["--caso", NEGATIVO, "--salida", str(salida)])
    assert codigo == 4
    assert salida.read_text(encoding="utf-8") == "evidencia previa"


def test_sin_clave_no_se_llama_al_proveedor(entorno, monkeypatch):
    proveedor = Proveedor()
    salida = entorno(proveedor)
    monkeypatch.delenv(smoke.VARIABLE_CLAVE)
    assert smoke.main(["--caso", NEGATIVO, "--salida", str(salida)]) == 2
    assert not proveedor.peticiones and not salida.exists()

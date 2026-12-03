"""Proveedor GPT (OpenAI) del piloto con transporte simulado; no acredita la API real."""

import asyncio
import json

import httpx
import pytest
from jsonschema import Draft202012Validator
from willakuy_rag.llm.gpt import BASE_URL, MODELO_POR_DEFECTO, ClienteGpt, crear_servicio_gpt
from willakuy_rag.respuestas.adaptador import ServicioGeneracion
from willakuy_rag.respuestas.errores import GeneracionAgotada, GeneracionError, MotivoGeneracion
from willakuy_rag.utils import RagUnavailableError

from .test_respuestas_adaptador import fuente

PROPUESTA = {
    "sin_evidencia": False,
    "afirmaciones": [{"texto": "Plazo sintético.", "citas": ["F1"]}],
}
CLAVE = "clave-sintetica-de-prueba"


def _respuesta(propuesta, finish_reason="stop"):
    return httpx.Response(
        200,
        json={
            "id": "chatcmpl-sintetico",
            "model": MODELO_POR_DEFECTO,
            "choices": [
                {"finish_reason": finish_reason, "message": {"content": json.dumps(propuesta)}}
            ],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
        },
    )


def _servicio(responder, modelo=MODELO_POR_DEFECTO):
    return ServicioGeneracion(
        ClienteGpt(CLAVE, modelo=modelo, transporte=httpx.MockTransport(responder))
    )


def test_gpt_usa_esquema_estricto_y_resuelve_la_cita():
    def responder(request):
        assert str(request.url) == f"{BASE_URL}/chat/completions"
        assert request.headers["authorization"] == f"Bearer {CLAVE}"
        peticion = json.loads(request.content)
        assert peticion["model"] == MODELO_POR_DEFECTO and not peticion["stream"]
        assert "max_tokens" not in peticion and peticion["max_completion_tokens"] == 1024
        assert peticion["temperature"] == 0
        assert "reasoning_effort" not in peticion
        formato = peticion["response_format"]
        assert formato["type"] == "json_schema" and formato["json_schema"]["strict"] is True
        esquema = formato["json_schema"]["schema"]
        Draft202012Validator.check_schema(esquema)
        Draft202012Validator(esquema).validate(PROPUESTA)
        return _respuesta(PROPUESTA)

    origen = fuente()
    salida = asyncio.run(_servicio(responder).responder("¿Cuál es el plazo?", [origen]))
    assert salida["estado"] == "respondida"
    assert salida["fuentes"] == [origen]
    assert salida["afirmaciones"] == PROPUESTA["afirmaciones"]


@pytest.mark.parametrize(
    ("modelo", "con_temperatura"),
    [("gpt-4o-mini", True), ("gpt-4.1-mini", True), ("gpt-5-mini", False), ("o4-mini", False)],
)
def test_temperatura_solo_para_modelos_que_la_aceptan(modelo, con_temperatura):
    def responder(request):
        peticion = json.loads(request.content)
        assert peticion["model"] == modelo
        assert ("temperature" in peticion) is con_temperatura
        return _respuesta(PROPUESTA)

    salida = asyncio.run(_servicio(responder, modelo).responder("¿Plazo?", [fuente()]))
    assert salida["estado"] == "respondida"


def test_sin_fuentes_se_abstiene_sin_enviar_peticion():
    salida = asyncio.run(
        _servicio(lambda _: pytest.fail("No debe invocar GPT")).responder("¿Cuál es el plazo?", [])
    )
    assert salida["estado"] == "sin_evidencia" and not salida["fuentes"]
    assert not salida["afirmaciones"]


def test_abstencion_del_modelo_con_pasajes_insuficientes():
    servicio = _servicio(lambda _: _respuesta({"sin_evidencia": True, "afirmaciones": []}))
    salida = asyncio.run(servicio.responder("¿Cuál es el plazo?", [fuente()]))
    assert salida["estado"] == "sin_evidencia" and not salida["fuentes"]


@pytest.mark.parametrize(
    ("problema", "motivo"),
    [
        ("401", MotivoGeneracion.NO_CONFIGURADO),
        ("404", MotivoGeneracion.NO_CONFIGURADO),
        ("429", MotivoGeneracion.PROVEEDOR_LIMITADO),
        ("500", MotivoGeneracion.RESPUESTA_INVALIDA),
        ("timeout", MotivoGeneracion.AGOTADO),
        ("truncada", MotivoGeneracion.RESPUESTA_INVALIDA),
        ("formato", MotivoGeneracion.PROPUESTA_INVALIDA),
        ("cita_ajena", MotivoGeneracion.PROPUESTA_INVALIDA),
    ],
)
def test_gpt_conserva_solo_la_evidencia_recuperada_en_errores(problema, motivo):
    llamadas = []

    def responder(request):
        llamadas.append(request)
        if problema in {"401", "404", "429", "500"}:
            return httpx.Response(int(problema), text="Cuerpo confidencial del proveedor")
        if problema == "timeout":
            raise httpx.ReadTimeout("Mensaje confidencial del proveedor")
        if problema == "truncada":
            return _respuesta(PROPUESTA, finish_reason="length")
        if problema == "formato":
            return _respuesta({"afirmaciones": [], "campo_ajeno": "dato"})
        return _respuesta(PROPUESTA | {"afirmaciones": [{"texto": "Texto", "citas": ["F5"]}]})

    origen = fuente()
    with pytest.raises(GeneracionError) as error:
        asyncio.run(_servicio(responder).responder("¿Cuál es el plazo?", [origen]))
    assert error.value.motivo is motivo and len(llamadas) == 1
    assert error.value.fuentes[0].a_dict() == origen
    assert isinstance(error.value, GeneracionAgotada) == (problema == "timeout")
    assert "confidencial" not in str(error.value)
    assert CLAVE not in str(error.value)


def test_repr_no_expone_la_clave():
    cliente = ClienteGpt(CLAVE, transporte=httpx.MockTransport(lambda _: _respuesta(PROPUESTA)))
    assert CLAVE not in repr(cliente)


def test_fabrica_exige_clave(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(RagUnavailableError, match="OPENAI_API_KEY"):
        crear_servicio_gpt()


def test_fabrica_usa_modelo_configurado_o_el_predeterminado(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", CLAVE)
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    assert crear_servicio_gpt()._generador._modelo == MODELO_POR_DEFECTO
    monkeypatch.setenv("OPENAI_MODEL", "gpt-4.1-mini")
    assert crear_servicio_gpt()._generador._modelo == "gpt-4.1-mini"


@pytest.mark.parametrize("modelo", ["con espacio", "a" * 200, "modelo/ruta", ""])
def test_fabrica_rechaza_modelo_invalido_sin_mostrarlo(monkeypatch, modelo):
    monkeypatch.setenv("OPENAI_API_KEY", CLAVE)
    monkeypatch.setenv("OPENAI_MODEL", modelo or " ")
    with pytest.raises(RagUnavailableError) as error:
        crear_servicio_gpt()
    assert CLAVE not in str(error.value)

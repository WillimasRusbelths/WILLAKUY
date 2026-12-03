import asyncio
import json

import httpx
import pytest
from jsonschema import Draft202012Validator
from willakuy_rag.llm.groq import BASE_URL, MODELO, ClienteGroq, crear_servicio_groq
from willakuy_rag.respuestas.adaptador import ServicioGeneracion
from willakuy_rag.respuestas.errores import GeneracionAgotada, GeneracionError, MotivoGeneracion
from willakuy_rag.utils import RagUnavailableError

from .test_respuestas_adaptador import fuente

PROPUESTA = {
    "sin_evidencia": False,
    "afirmaciones": [{"texto": "Plazo sintético.", "citas": ["F1"]}],
}


def _respuesta(propuesta):
    return httpx.Response(
        200,
        json={
            "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(propuesta)}}]
        },
    )


def _servicio(responder):
    return ServicioGeneracion(
        ClienteGroq("clave-sintetica", transporte=httpx.MockTransport(responder))
    )


def test_groq_usa_esquema_estricto_y_resuelve_la_cita():
    def responder(request):
        assert str(request.url) == f"{BASE_URL}/chat/completions"
        peticion = json.loads(request.content)
        assert peticion["model"] == MODELO and not peticion["stream"]
        assert "max_tokens" not in peticion and peticion["max_completion_tokens"] == 1024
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


def test_sin_fuentes_se_abstiene_sin_enviar_peticion():
    salida = asyncio.run(
        _servicio(lambda _: pytest.fail("No debe invocar Groq")).responder("¿Cuál es el plazo?", [])
    )
    assert salida["estado"] == "sin_evidencia" and not salida["fuentes"]
    assert not salida["afirmaciones"]


def test_abstencion_del_proveedor_con_pasajes_insuficientes():
    servicio = _servicio(lambda _: _respuesta({"sin_evidencia": True, "afirmaciones": []}))
    salida = asyncio.run(servicio.responder("¿Cuál es el plazo?", [fuente()]))
    assert salida["estado"] == "sin_evidencia" and not salida["fuentes"]


@pytest.mark.parametrize(
    ("problema", "motivo"),
    [
        ("429", MotivoGeneracion.PROVEEDOR_LIMITADO),
        ("timeout", MotivoGeneracion.AGOTADO),
        ("formato", MotivoGeneracion.PROPUESTA_INVALIDA),
        ("cita_ajena", MotivoGeneracion.PROPUESTA_INVALIDA),
    ],
)
def test_groq_conserva_solo_la_evidencia_recuperada_en_errores(problema, motivo):
    llamadas = []

    def responder(request):
        llamadas.append(request)
        if problema == "429":
            return httpx.Response(429, text="Cuerpo confidencial del proveedor")
        if problema == "timeout":
            raise httpx.ReadTimeout("Mensaje confidencial del proveedor")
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


def test_fabrica_exige_configuracion_explicita(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(RagUnavailableError, match="GROQ_API_KEY"):
        crear_servicio_groq()

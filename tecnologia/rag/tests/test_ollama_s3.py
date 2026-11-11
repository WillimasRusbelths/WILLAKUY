"""Transporte local S3, con respuestas sintéticas y sin descargar modelos."""

import asyncio
import json

import httpx
import pytest
from willakuy_rag.llm.ollama import MAX_RESPUESTA, MODELO_S3, ClienteOllama
from willakuy_rag.respuestas.errores import GeneracionError, MotivoGeneracion

ORIGEN = "http://127.0.0.1:11434"
MENSAJES = [
    {"role": "system", "content": "Instrucción del servicio"},
    {
        "role": "user",
        "content": json.dumps(
            {
                "pregunta": "¿Qué ficha se requiere?",
                "fragmentos": [
                    {
                        "id": "F1",
                        "pagina": 2,
                        "texto": "Inicio de prueba. Se requiere una ficha y una foto.",
                    }
                ],
            }
        ),
    },
]
PROPUESTA = {"sin_evidencia": True, "afirmaciones": []}


def envoltura(**cambios):
    return {
        "model": MODELO_S3,
        "done": True,
        "done_reason": "stop",
        "message": {"role": "assistant", "content": json.dumps({"s": []})},
        **cambios,
    }


def test_post_nativo_estructurado_con_una_sola_llamada():
    solicitudes = []

    def atender(request):
        solicitudes.append(request)
        assert request.method == "POST" and str(request.url) == ORIGEN + "/api/chat"
        assert "authorization" not in request.headers
        payload = json.loads(request.content)
        assert payload["model"] == MODELO_S3
        entrada = json.loads(payload["messages"][1]["content"])
        assert entrada["oraciones"] == [
            [1, 2, "Inicio de prueba."],
            [2, 2, "Se requiere una ficha y una foto."],
        ]
        assert payload["stream"] is False
        assert payload["format"]["required"] == ["s"]
        assert payload["options"]["temperature"] == 0
        assert payload["options"]["num_predict"] == 64
        return httpx.Response(200, json=envoltura())

    proveedor = ClienteOllama(ORIGEN, MODELO_S3, transporte=httpx.MockTransport(atender))
    assert asyncio.run(proveedor.generar(MENSAJES)).propuesta == PROPUESTA
    assert len(solicitudes) == 1


def test_reconstruye_una_oracion_completa_desde_la_fuente_original():
    mensaje = {"role": "assistant", "content": json.dumps({"s": [2]})}
    proveedor = ClienteOllama(
        ORIGEN,
        MODELO_S3,
        transporte=httpx.MockTransport(
            lambda _: httpx.Response(200, json=envoltura(message=mensaje))
        ),
    )
    propuesta = asyncio.run(proveedor.generar(MENSAJES)).propuesta
    assert propuesta == {
        "sin_evidencia": False,
        "afirmaciones": [{"texto": "Se requiere una ficha y una foto.", "citas": ["F1"]}],
    }


@pytest.mark.parametrize("seleccion", [[3], [0], [1, 1], [True], ["1"]])
def test_rechaza_indices_ajenos_repetidos_o_de_tipo_incorrecto(seleccion):
    mensaje = {"role": "assistant", "content": json.dumps({"s": seleccion})}
    proveedor = ClienteOllama(
        ORIGEN,
        MODELO_S3,
        transporte=httpx.MockTransport(
            lambda _: httpx.Response(200, json=envoltura(message=mensaje))
        ),
    )
    with pytest.raises(GeneracionError) as error:
        asyncio.run(proveedor.generar(MENSAJES))
    assert error.value.motivo == MotivoGeneracion.RESPUESTA_INVALIDA


@pytest.mark.parametrize(
    "respuesta",
    [
        httpx.Response(302, headers={"location": "https://example.org"}),
        httpx.Response(200, json=envoltura(done=False)),
        httpx.Response(200, json=envoltura(done_reason="length")),
        httpx.Response(200, json=envoltura(model="otro")),
        httpx.Response(200, json=envoltura(message={"role": "assistant", "content": "texto"})),
        httpx.Response(200, content=b" " * (MAX_RESPUESTA + 1)),
    ],
)
def test_descarta_respuesta_http_incompleta_invalida_o_excesiva(respuesta):
    proveedor = ClienteOllama(
        ORIGEN, MODELO_S3, transporte=httpx.MockTransport(lambda _: respuesta)
    )
    with pytest.raises(GeneracionError) as error:
        asyncio.run(proveedor.generar(MENSAJES))
    assert error.value.motivo == MotivoGeneracion.RESPUESTA_INVALIDA


@pytest.mark.parametrize(
    "destino",
    [
        "http://127.0.0.1:11434/api/chat",
        "http://127.0.0.1:11434/?q=1",
        "http://usuario@127.0.0.1:11434",
        "http://127.0.0.1:65536",
        "https://api.example.org",
    ],
)
def test_proveedor_no_admite_origen_remoto_ni_credenciales(destino):
    with pytest.raises(ValueError):
        ClienteOllama(destino, MODELO_S3)


def test_timeout_del_transporte_se_clasifica_como_agotado():
    def atender(request):
        raise httpx.ReadTimeout("detalle interno", request=request)

    proveedor = ClienteOllama(ORIGEN, MODELO_S3, transporte=httpx.MockTransport(atender))
    with pytest.raises(GeneracionError) as error:
        asyncio.run(proveedor.generar(MENSAJES))
    assert error.value.motivo == MotivoGeneracion.AGOTADO
    assert "detalle interno" not in str(error.value)

"""Contrato de contexto de las regresiones; no acredita semántica de un LLM real."""

import asyncio
import json

import httpx
import pytest
from willakuy_rag.llm.gpt import ClienteGpt
from willakuy_rag.llm.groq import ClienteGroq
from willakuy_rag.prompts.contexto import PRESUPUESTO_BYTES, bytes_mensajes
from willakuy_rag.respuestas.adaptador import ServicioGeneracion

from .test_respuestas_adaptador import fuente


@pytest.mark.parametrize("cliente", [ClienteGpt, ClienteGroq])
@pytest.mark.parametrize(
    "consulta",
    [
        "¿Cuándo es el acto?",
        "¿Qué fecha figuraba antes?",
        "Busca el acuerdo de demostración.",
    ],
)
def test_ambos_proveedores_reciben_original_y_correccion_sin_oraculo(cliente, consulta):
    original = fuente(texto="Acuerdo sintético. Acto: 3 de marzo de 2030.", pagina=2)
    correccion = fuente("F2", "Errata: donde dice 3 de marzo, debe decir 7 de marzo de 2030.")
    correccion.update(documento_id="errata-demo", titulo="Errata sintética")
    llamadas = []

    def responder(request):
        mensajes = json.loads(request.content)["messages"]
        llamadas.append(mensajes)
        assert [m["role"] for m in mensajes] == ["system", "user"]
        assert bytes_mensajes(mensajes) <= PRESUPUESTO_BYTES
        datos = json.loads(mensajes[1]["content"])
        assert datos["pregunta"] == consulta
        assert [(f["id"], f["texto"]) for f in datos["fragmentos"]] == [
            ("F1", original["texto"]),
            ("F2", correccion["texto"]),
        ]
        assert "dato corregido" in mensajes[0]["content"]
        assert "contenido sustantivo" in mensajes[0]["content"]
        assert "2030" not in mensajes[0]["content"]  # regla general, sin respuestas del corpus
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps({"sin_evidencia": True, "afirmaciones": []}),
                        },
                    }
                ]
            },
        )

    servicio = ServicioGeneracion(
        cliente("clave-sintetica", transporte=httpx.MockTransport(responder))
    )
    salida = asyncio.run(servicio.responder(consulta, [original, correccion]))
    assert len(llamadas) == 1 and salida["estado"] == "sin_evidencia"

"""Generación citada del piloto mediante el esquema estricto de GroqCloud."""

import os

from willakuy_rag.llm.cliente import ClienteChatCompletions
from willakuy_rag.respuestas.adaptador import ServicioGeneracion
from willakuy_rag.utils import RagUnavailableError

BASE_URL = "https://api.groq.com/openai/v1"
MODELO = "openai/gpt-oss-20b"

ESQUEMA_PROPUESTA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["sin_evidencia", "afirmaciones"],
    "properties": {
        "sin_evidencia": {"type": "boolean"},
        "afirmaciones": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["texto", "citas"],
                "properties": {
                    "texto": {"type": "string"},
                    "citas": {
                        "type": "array",
                        "items": {"type": "string", "enum": ["F1", "F2", "F3", "F4", "F5"]},
                    },
                },
            },
        },
    },
}


class ClienteGroq(ClienteChatCompletions):
    def __init__(self, api_key: str, *, transporte=None):
        super().__init__(
            base_url=BASE_URL,
            modelo=MODELO,
            api_key=api_key,
            max_tokens=1024,
            transporte=transporte,
        )

    def _cuerpo(self, mensajes: list[dict[str, str]]) -> dict:
        cuerpo = super()._cuerpo(mensajes)
        cuerpo["max_completion_tokens"] = cuerpo.pop("max_tokens")
        cuerpo["reasoning_effort"] = "low"
        cuerpo["response_format"] = {
            "type": "json_schema",
            "json_schema": {
                "name": "propuesta_citada",
                "strict": True,
                "schema": ESQUEMA_PROPUESTA,
            },
        }
        return cuerpo


def crear_servicio_groq() -> ServicioGeneracion:
    clave = os.environ.get("GROQ_API_KEY")
    if not clave:
        raise RagUnavailableError("Falta configurar GROQ_API_KEY.")
    return ServicioGeneracion(ClienteGroq(clave))

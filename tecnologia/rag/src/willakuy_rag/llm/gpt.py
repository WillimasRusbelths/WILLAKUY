"""Generación citada del piloto con modelos GPT de la API de OpenAI (Chat Completions).

Reemplaza a GroqCloud como proveedor del piloto (ver docs/00-gestion/cambio-proveedor-llm-gpt.md).
Usa el mismo esquema estricto que Groq: el modelo solo puede devolver `sin_evidencia` y
afirmaciones con citas F1…F5; las fuentes las sigue resolviendo el servidor.
"""

import os
import re

from willakuy_rag.llm.cliente import ClienteChatCompletions
from willakuy_rag.llm.groq import ESQUEMA_PROPUESTA
from willakuy_rag.respuestas.adaptador import ServicioGeneracion
from willakuy_rag.utils import RagUnavailableError

BASE_URL = "https://api.openai.com/v1"
# Modelo por defecto listado como compatible con Structured Outputs en la guía oficial.
# El operador puede fijar otro con OPENAI_MODEL sin cambiar código.
MODELO_POR_DEFECTO = "gpt-4o-mini"
MAX_TOKENS = 1024
# Los modelos de razonamiento (o1/o3/o4…, gpt-5 y posteriores) rechazan `temperature`
# distinta de la predeterminada; solo la familia gpt-4* recibe temperature=0.
_ACEPTA_TEMPERATURA = re.compile(r"^(ft:)?gpt-4")
_MODELO_VALIDO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


class ClienteGpt(ClienteChatCompletions):
    def __init__(self, api_key: str, *, modelo: str = MODELO_POR_DEFECTO, transporte=None):
        if not isinstance(modelo, str) or not _MODELO_VALIDO.fullmatch(modelo):
            raise ValueError("Modelo GPT inválido.")
        super().__init__(
            base_url=BASE_URL,
            modelo=modelo,
            api_key=api_key,
            max_tokens=MAX_TOKENS,
            transporte=transporte,
        )
        self._con_temperatura = bool(_ACEPTA_TEMPERATURA.match(modelo))

    def __repr__(self) -> str:
        return f"ClienteGpt(modelo={self._modelo!r}, clave=<oculta>)"

    def _cuerpo(self, mensajes: list[dict[str, str]]) -> dict:
        cuerpo = super()._cuerpo(mensajes)
        # OpenAI reemplazó max_tokens por max_completion_tokens en Chat Completions.
        cuerpo["max_completion_tokens"] = cuerpo.pop("max_tokens")
        if not self._con_temperatura:
            cuerpo.pop("temperature", None)
        cuerpo["response_format"] = {
            "type": "json_schema",
            "json_schema": {
                "name": "propuesta_citada",
                "strict": True,
                "schema": ESQUEMA_PROPUESTA,
            },
        }
        return cuerpo


def crear_servicio_gpt() -> ServicioGeneracion:
    """Fábrica sin argumentos. Lee OPENAI_API_KEY (obligatoria) y OPENAI_MODEL (opcional)."""
    clave = os.environ.get("OPENAI_API_KEY")
    if not clave:
        raise RagUnavailableError("Falta configurar OPENAI_API_KEY.")
    modelo = os.environ.get("OPENAI_MODEL") or MODELO_POR_DEFECTO
    try:
        return ServicioGeneracion(ClienteGpt(clave, modelo=modelo))
    except ValueError:
        # Nunca se incluye la clave ni el valor recibido en el mensaje.
        raise RagUnavailableError("Configuración del proveedor GPT inválida.") from None

"""Transporte nativo de Ollama para el perfil local del Sprint 3."""

import asyncio
import json
from urllib.parse import urlsplit

import httpx
from willakuy_rag.respuestas.errores import GeneracionError, MotivoGeneracion
from willakuy_rag.respuestas.modelos import MAX_AFIRMACIONES, MAX_CITAS, MAX_TEXTO, SalidaGenerador

MODELO_S3 = "qwen3:4b-instruct-2507-q4_K_M"
CONTEXTO_S3 = 8192
HILOS_CPU_S3 = 2
PLAZO_TOTAL = 20.0
PLAZO_CONEXION = 2.0
MAX_RESPUESTA = 64 * 1024

ESQUEMA_PROPUESTA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["sin_evidencia", "afirmaciones"],
    "properties": {
        "sin_evidencia": {"type": "boolean"},
        "afirmaciones": {
            "type": "array",
            "maxItems": MAX_AFIRMACIONES,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["texto", "citas"],
                "properties": {
                    "texto": {"type": "string", "minLength": 1, "maxLength": MAX_TEXTO},
                    "citas": {
                        "type": "array",
                        "minItems": 1,
                        "maxItems": MAX_CITAS,
                        "items": {"type": "string", "enum": ["F1", "F2", "F3", "F4", "F5"]},
                    },
                },
            },
        },
    },
}


def _url_chat(base_url: str) -> str:
    if not base_url.isascii() or not base_url.isprintable() or " " in base_url:
        raise ValueError("Origen local de Ollama inválido.")
    partes = urlsplit(base_url)
    if (
        partes.scheme != "http"
        or partes.hostname not in {"127.0.0.1", "::1"}
        or partes.port is None
        or partes.username is not None
        or partes.path not in ("", "/")
        or partes.query
        or partes.fragment
    ):
        raise ValueError("Configure Ollama en un origen HTTP de loopback con puerto.")
    return base_url.rstrip("/") + "/api/chat"


class ClienteOllama:
    def __init__(
        self,
        base_url: str,
        modelo: str,
        *,
        transporte: httpx.AsyncBaseTransport | None = None,
    ):
        if modelo != MODELO_S3:
            raise ValueError("Configure el modelo local fijado para el Sprint 3.")
        self._url = _url_chat(base_url)
        self._modelo = modelo
        self._transporte = transporte

    async def generar(self, mensajes: list[dict[str, str]]) -> SalidaGenerador:
        cuerpo = {
            "model": self._modelo,
            "messages": mensajes,
            "stream": False,
            "format": ESQUEMA_PROPUESTA,
            "options": {
                "temperature": 0,
                "seed": 42,
                "num_ctx": CONTEXTO_S3,
                "num_predict": 256,
                "num_thread": HILOS_CPU_S3,
            },
        }
        try:
            async with asyncio.timeout(PLAZO_TOTAL):
                crudo = await self._solicitar(cuerpo)
                datos = json.loads(crudo)
                if (
                    datos["model"] != self._modelo
                    or datos["done"] is not True
                    or datos["done_reason"] != "stop"
                    or datos["message"]["role"] != "assistant"
                ):
                    raise GeneracionError(MotivoGeneracion.RESPUESTA_INVALIDA)
                contenido = datos["message"]["content"]
                if not isinstance(contenido, str):
                    raise GeneracionError(MotivoGeneracion.RESPUESTA_INVALIDA)
                propuesta = json.loads(contenido)
                return SalidaGenerador(propuesta, {"model": self._modelo})
        except (TimeoutError, httpx.TimeoutException):
            raise GeneracionError(MotivoGeneracion.AGOTADO) from None
        except httpx.HTTPError:
            raise GeneracionError(MotivoGeneracion.CONEXION) from None
        except (ValueError, KeyError, TypeError, RecursionError):
            raise GeneracionError(MotivoGeneracion.RESPUESTA_INVALIDA) from None

    async def _solicitar(self, cuerpo: dict) -> bytearray:
        recibido = bytearray()
        async with httpx.AsyncClient(
            transport=self._transporte,
            timeout=httpx.Timeout(PLAZO_TOTAL, connect=PLAZO_CONEXION),
            trust_env=False,
            follow_redirects=False,
        ) as cliente:
            async with cliente.stream("POST", self._url, json=cuerpo) as respuesta:
                if respuesta.status_code != 200:
                    raise GeneracionError(MotivoGeneracion.RESPUESTA_INVALIDA)
                async for trozo in respuesta.aiter_bytes():
                    if len(recibido) + len(trozo) > MAX_RESPUESTA:
                        raise GeneracionError(MotivoGeneracion.RESPUESTA_INVALIDA)
                    recibido.extend(trozo)
        return recibido

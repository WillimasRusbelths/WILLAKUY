"""Fábrica sin argumentos del servicio de generación (S3, J2/H2) — PROPUESTA sin aprobar.

El backend (PR #28) acepta `Callable[[], ServicioRespuesta]` y la llama una vez en un hilo al
arrancar, solo si `WILLAKUY_LLM_ENABLED=true`. Si falta configuración se lanza una excepción
y el backend deja la generación deshabilitada (503) sin afectar SQL ni el GET documental.

Variables (los nombres de URL y modelo coinciden con el preflight de I2):
`WILLAKUY_LLM_BASE_URL`, `WILLAKUY_LLM_MODEL` y `WILLAKUY_LLM_API_KEY`. No hay valores por
defecto: un destino externo solo se usa si el operador lo configura. Nunca se registran.
"""

import os
from collections.abc import Mapping

from willakuy_rag.llm.cliente import ClienteChatCompletions
from willakuy_rag.respuestas.adaptador import ServicioGeneracion
from willakuy_rag.utils import RagUnavailableError

VARIABLES = ("WILLAKUY_LLM_BASE_URL", "WILLAKUY_LLM_MODEL", "WILLAKUY_LLM_API_KEY")


def crear_servicio_generacion(entorno: Mapping[str, str] | None = None) -> ServicioGeneracion:
    """Construye el servicio con el cliente real. `transporte` solo existe en tests."""
    entorno = os.environ if entorno is None else entorno
    faltantes = [nombre for nombre in VARIABLES if not entorno.get(nombre)]
    if faltantes:
        # Solo nombres de variables, nunca valores.
        raise RagUnavailableError(f"Falta configuración del generador: {', '.join(faltantes)}.")
    cliente = ClienteChatCompletions(
        base_url=entorno["WILLAKUY_LLM_BASE_URL"],
        modelo=entorno["WILLAKUY_LLM_MODEL"],
        api_key=entorno["WILLAKUY_LLM_API_KEY"],
    )
    return ServicioGeneracion(cliente)

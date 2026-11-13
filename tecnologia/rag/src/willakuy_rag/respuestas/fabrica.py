"""Compone el servicio de respuesta con el proveedor local configurado por el operador."""

import os
from collections.abc import Mapping

from willakuy_rag.llm.ollama import ClienteOllama
from willakuy_rag.respuestas.adaptador import ServicioGeneracion
from willakuy_rag.utils import RagUnavailableError

VARIABLES = ("WILLAKUY_LLM_BASE_URL", "WILLAKUY_LLM_MODEL")


def crear_servicio_generacion(entorno: Mapping[str, str] | None = None) -> ServicioGeneracion:
    entorno = os.environ if entorno is None else entorno
    faltantes = [nombre for nombre in VARIABLES if not entorno.get(nombre)]
    if faltantes:
        raise RagUnavailableError(f"Falta configuración del generador: {', '.join(faltantes)}.")
    return ServicioGeneracion(ClienteOllama(entorno[VARIABLES[0]], entorno[VARIABLES[1]]))

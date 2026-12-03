"""Punto de entrada FastAPI para el perfil explícito del piloto con generación citada.

El proveedor se elige con WILLAKUY_LLM_PROVIDER:
- `openai` (predeterminado): modelos GPT de OpenAI; requiere OPENAI_API_KEY.
- `groq`: perfil anterior con GroqCloud; requiere GROQ_API_KEY.
Un valor desconocido o una clave ausente dejan la generación en 503 sin afectar
SQL ni la búsqueda documental. Ver docs/00-gestion/cambio-proveedor-llm-gpt.md.
"""

import os

from fastapi import FastAPI
from willakuy_rag.llm.gpt import crear_servicio_gpt
from willakuy_rag.llm.groq import crear_servicio_groq
from willakuy_rag.utils import RagUnavailableError

from willakuy_backend.api import create_app as crear_api
from willakuy_backend.config import Settings

PROVEEDOR_POR_DEFECTO = "openai"


def crear_servicio_respuesta():
    """Fábrica sin argumentos que el backend invoca una vez al arrancar."""
    proveedor = os.environ.get("WILLAKUY_LLM_PROVIDER") or PROVEEDOR_POR_DEFECTO
    # Búsqueda en tiempo de llamada: permite sustituir las fábricas en pruebas.
    fabricas = {"openai": crear_servicio_gpt, "groq": crear_servicio_groq}
    if proveedor not in fabricas:
        raise RagUnavailableError("WILLAKUY_LLM_PROVIDER debe ser openai o groq.")
    return fabricas[proveedor]()


def create_app(settings: Settings | None = None) -> FastAPI:
    return crear_api(settings, respuesta_factory=crear_servicio_respuesta)

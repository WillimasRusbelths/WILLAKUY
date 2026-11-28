"""Punto de entrada FastAPI para el perfil explícito del piloto con Groq."""

from fastapi import FastAPI
from willakuy_rag.llm.groq import crear_servicio_groq

from willakuy_backend.api import create_app as crear_api
from willakuy_backend.config import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    return crear_api(settings, respuesta_factory=crear_servicio_groq)

"""Servicio de respuesta con la frontera del backend (S3, J1/J2).

El backend recupera, deduplica y numera las fuentes (F1…F5) y entrega este servicio como
`responder(consulta, fuentes) -> dict` más `cerrar()`. Aquí solo se genera: el prompt, la
única llamada al proveedor, la validación estricta y la resolución de citas contra el mapa
del servidor. El cupo único y el plazo de 25 s pertenecen al backend.

Mapeo de errores hacia el backend (cualquier excepción distinta de `TimeoutError` es 503):
`GeneracionAgotada` (también `TimeoutError`) → 504; el resto de `GeneracionError` → 503;
entradas inválidas del backend se tratan como 503 sin invocar al proveedor.
"""

from typing import Any

from willakuy_rag.respuestas.errores import GeneracionAgotada, GeneracionError, MotivoGeneracion
from willakuy_rag.respuestas.evidencias import (
    EvidenciaInvalida,
    fuentes_numeradas,
    normalizar_consulta,
)
from willakuy_rag.respuestas.servicio import Generador, generar_desde_fuentes


class ServicioGeneracion:
    """Cumple el protocolo `ServicioRespuesta` del backend (PR #28), sin importarlo."""

    def __init__(self, generador: Generador):
        self._generador = generador
        self._cerrado = False

    async def responder(self, consulta: str, fuentes: list[dict]) -> dict[str, Any]:
        """Devuelve el cuerpo 200 de J1 como `dict`. Falla con `GeneracionError` (503) o
        `GeneracionAgotada` (504); nunca fabrica fuentes a partir de la salida del modelo."""
        if self._cerrado:
            raise GeneracionError(MotivoGeneracion.NO_CONFIGURADO)
        try:
            texto = normalizar_consulta(consulta)
            confiables = fuentes_numeradas(fuentes)
        except (ValueError, EvidenciaInvalida):
            raise GeneracionError(MotivoGeneracion.PROPUESTA_INVALIDA) from None
        try:
            respuesta = await generar_desde_fuentes(self._generador, texto, confiables)
        except GeneracionError as error:
            if error.motivo is MotivoGeneracion.AGOTADO and not isinstance(error, TimeoutError):
                raise GeneracionAgotada(error.fuentes, error.metadatos) from None
            raise
        return respuesta.a_dict()

    async def cerrar(self) -> None:
        """Idempotente. El transporte abre y cierra su conexión en cada llamada; si el
        generador expone `aclose()` se libera aquí."""
        if self._cerrado:
            return
        self._cerrado = True
        aclose = getattr(self._generador, "aclose", None)
        if aclose is not None:
            await aclose()

"""Servicio de respuesta documental con retriever y generador inyectables (S3, H2).

El servicio hace como máximo una llamada al generador y no reintenta. Las fuentes de la
respuesta salen siempre del mapa construido aquí, nunca de lo que diga el modelo. El cupo de
generación y el plazo de operación de 25 s pertenecen a la integración del backend (J2).
"""

from typing import Protocol

from willakuy_rag.prompts.contexto import construir_mensajes
from willakuy_rag.respuestas.errores import GeneracionError, MotivoGeneracion
from willakuy_rag.respuestas.evidencias import (
    LIMITE_EVIDENCIAS,
    EvidenciaInvalida,
    normalizar_consulta,
    preparar_evidencias,
)
from willakuy_rag.respuestas.modelos import (
    Fuente,
    PropuestaInvalida,
    RespuestaDocumental,
    SalidaGenerador,
    validar_propuesta,
)
from willakuy_rag.utils import RagUnavailableError


class Recuperador(Protocol):
    async def buscar(self, consulta: str, limite: int = 5) -> list[dict]: ...


class Generador(Protocol):
    """Recibe los mensajes ya acotados y devuelve la propuesta sin validar.

    Debe levantar `GeneracionError` ante cualquier fallo; no recibe fuentes ni IDs de
    destino distintos de los que figuran en los mensajes.
    """

    async def generar(self, mensajes: list[dict[str, str]]) -> SalidaGenerador: ...


class ServicioRespuesta:
    def __init__(self, retriever: Recuperador, generador: Generador):
        self._retriever = retriever
        self._generador = generador

    async def responder(self, consulta: str) -> RespuestaDocumental:
        """`ValueError` por consulta inválida y `RagUnavailableError` se propagan sin generar;
        los fallos del generador salen como `GeneracionError` con la evidencia confiable."""
        texto = normalizar_consulta(consulta)
        fragmentos = await self._retriever.buscar(texto, LIMITE_EVIDENCIAS)
        try:
            fuentes = preparar_evidencias(fragmentos)
        except EvidenciaInvalida:
            raise RagUnavailableError("Evidencia documental inconsistente.") from None
        return await generar_desde_fuentes(self._generador, texto, fuentes)


async def generar_desde_fuentes(
    generador: Generador, texto: str, fuentes: tuple[Fuente, ...]
) -> RespuestaDocumental:
    """Núcleo común: una llamada como máximo, validación estricta y citas resueltas aquí.

    `texto` ya está normalizado y `fuentes` verificadas y numeradas por el servidor.
    """
    if not fuentes:
        return RespuestaDocumental(texto, "sin_evidencia", (), ())

    try:
        mensajes, incluidas = construir_mensajes(texto, fuentes)
    except GeneracionError as error:
        raise GeneracionError(error.motivo, fuentes, error.metadatos) from None
    try:
        salida = await generador.generar(mensajes)
    except GeneracionError as error:
        raise GeneracionError(error.motivo, fuentes, error.metadatos) from None
    except TimeoutError:
        raise GeneracionError(MotivoGeneracion.AGOTADO, fuentes) from None
    except Exception:
        raise GeneracionError(MotivoGeneracion.RESPUESTA_INVALIDA, fuentes) from None

    if not isinstance(salida, SalidaGenerador):
        raise GeneracionError(MotivoGeneracion.RESPUESTA_INVALIDA, fuentes)
    try:
        propuesta = validar_propuesta(
            salida.propuesta, frozenset(fuente.cita_id for fuente in incluidas)
        )
    except PropuestaInvalida:
        raise GeneracionError(
            MotivoGeneracion.PROPUESTA_INVALIDA, fuentes, salida.metadatos
        ) from None
    if propuesta.sin_evidencia:
        return RespuestaDocumental(texto, "sin_evidencia", (), (), salida.metadatos)

    citadas = {cita for afirmacion in propuesta.afirmaciones for cita in afirmacion.citas}
    resueltas = tuple(fuente for fuente in incluidas if fuente.cita_id in citadas)
    return RespuestaDocumental(
        texto, "respondida", propuesta.afirmaciones, resueltas, salida.metadatos
    )

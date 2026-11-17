"""Composición HTTP independiente. El adaptador real de Henry sigue pendiente de H1/H2."""

import asyncio
import inspect
from collections.abc import Callable
from dataclasses import dataclass, field
from hashlib import sha256
from time import monotonic
from typing import Protocol

from willakuy_backend import rag
from willakuy_backend.schemas import FuenteRespuesta, RespuestaDocumental

PLAZO_OPERACION = 25.0


class ServicioRespuesta(Protocol):
    """Frontera de composición del backend, no una fábrica atribuida al paquete RAG.

    H1/H2 conectarán el servicio público real mediante un adaptador. Aquí no hay
    transporte LLM, prompts ni implementación alternativa del motor de Henry.
    """

    async def responder(self, consulta: str, fuentes: list[dict]) -> dict: ...

    async def cerrar(self) -> None: ...


class FalloGeneracion(Exception):
    def __init__(self, status: int, fuentes: list[FuenteRespuesta] | None = None):
        super().__init__()
        self.status = status
        self.fuentes = list(fuentes or [])


@dataclass
class Operacion:
    plazo: float
    fuentes: list[FuenteRespuesta] = field(default_factory=list)
    expirada: bool = False


class CicloRespuesta:
    def __init__(self, factory: Callable[[], ServicioRespuesta] | None):
        self.factory = factory
        self.servicio: ServicioRespuesta | None = None
        self.preparacion: asyncio.Task | None = None
        self.activa: asyncio.Task | None = None
        self.cerrando = False

    def iniciar(self) -> None:
        self.preparacion = asyncio.create_task(self._iniciar())

    async def _iniciar(self) -> None:
        if self.factory is None:
            return
        try:
            servicio = await asyncio.to_thread(self.factory)
            if not all(
                inspect.iscoroutinefunction(getattr(servicio, name, None))
                for name in ("responder", "cerrar")
            ):
                cerrar = getattr(servicio, "cerrar", None)
                if inspect.iscoroutinefunction(cerrar):
                    await cerrar()
                return
            self.servicio = servicio
        except Exception:
            # La configuración o excepción del proveedor no se publica en HTTP.
            return

    async def _ejecutar(
        self, cargar: Callable[[], rag.ProveedorRag], consulta: str, operacion: Operacion
    ) -> RespuestaDocumental:
        try:
            fragmentos = await rag.buscar(cargar(), consulta, 5)
            vistos = set()
            fuentes = []
            for fragmento in fragmentos:
                identidad = (
                    fragmento.documento_id,
                    fragmento.version,
                    fragmento.pagina,
                    sha256(fragmento.texto.encode("utf-8")).hexdigest(),
                )
                if identidad in vistos:
                    continue
                vistos.add(identidad)
                fuentes.append(
                    FuenteRespuesta(
                        cita_id=f"F{len(fuentes) + 1}",
                        **fragmento.model_dump(exclude={"puntuacion"}),
                    )
                )
            # Publicar solo después de validar la lista completa del proveedor.
            operacion.fuentes = fuentes
            if operacion.expirada or monotonic() >= operacion.plazo:
                raise FalloGeneracion(504, fuentes)
            if not fuentes:
                return RespuestaDocumental(
                    consulta=consulta, estado="sin_evidencia", afirmaciones=[], fuentes=[]
                )
            if self.servicio is None:
                raise FalloGeneracion(503, fuentes)
            # Copias para que el adaptador no modifique el mapa confiable.
            salida = await self.servicio.responder(consulta, [f.model_dump() for f in fuentes])
            respuesta = RespuestaDocumental.model_validate(salida, strict=True)
            mapa = {f.cita_id: f for f in fuentes}
            if respuesta.consulta != consulta or any(
                mapa.get(f.cita_id) != f for f in respuesta.fuentes
            ):
                raise ValueError("Salida ajena a la solicitud")
            if operacion.expirada or monotonic() >= operacion.plazo:
                raise FalloGeneracion(504, fuentes)
            return respuesta
        except FalloGeneracion as exc:
            # Nunca aceptar fuentes aportadas en una excepción externa.
            status = exc.status if exc.status in {503, 504} else 503
            raise FalloGeneracion(status, operacion.fuentes) from None
        except TimeoutError:
            raise FalloGeneracion(504, operacion.fuentes) from None
        except Exception:
            raise FalloGeneracion(503, operacion.fuentes) from None

    @staticmethod
    def _observar(tarea: asyncio.Task) -> None:
        if not tarea.cancelled():
            tarea.exception()

    async def responder(
        self, cargar: Callable[[], rag.ProveedorRag], consulta: str
    ) -> RespuestaDocumental:
        if self.cerrando:
            raise FalloGeneracion(503)
        # Comprobación y asignación sin await: un cupo por event loop/proceso.
        if self.activa is not None and not self.activa.done():
            raise FalloGeneracion(429)
        operacion = Operacion(plazo=monotonic() + PLAZO_OPERACION)
        tarea = self.activa = asyncio.create_task(self._ejecutar(cargar, consulta, operacion))
        tarea.add_done_callback(self._observar)
        try:
            terminadas, _ = await asyncio.wait({tarea}, timeout=PLAZO_OPERACION)
            if not terminadas or monotonic() >= operacion.plazo:
                raise FalloGeneracion(504, operacion.fuentes)
            return tarea.result()
        finally:
            operacion.expirada = True
            # No cancelar ni olvidar hilos RAG subyacentes. Si el HTTP agota su
            # plazo o se cancela, el cupo sigue ocupado hasta observar el trabajo.
            # La marca impide iniciar inferencia tras una recuperación tardía.

    async def cerrar(self) -> None:
        self.cerrando = True
        if self.preparacion is not None:
            await asyncio.shield(self.preparacion)
        if self.activa is not None:
            await asyncio.gather(self.activa, return_exceptions=True)
        if self.servicio is not None:
            try:
                await self.servicio.cerrar()
            finally:
                self.servicio = None

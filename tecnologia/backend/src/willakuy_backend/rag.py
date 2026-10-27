import asyncio
import inspect
from dataclasses import dataclass
from importlib import import_module
from typing import Protocol

from pydantic import TypeAdapter, ValidationError

from willakuy_backend.schemas import Fragmento


class Retriever(Protocol):
    async def preparar(self) -> None: ...

    async def comprobar_disponibilidad(self) -> None: ...

    async def buscar(self, consulta: str, limite: int = 5) -> list[dict]: ...


class ServicioRagNoDisponible(Exception):
    pass


@dataclass(frozen=True)
class ProveedorRag:
    retriever: Retriever
    error_no_disponible: type[Exception]


def cargar_proveedor(factory_path: str | None) -> ProveedorRag:
    """Carga una fabrica real del paquete de Henry, nunca un proveedor simulado."""
    if not factory_path:
        raise ServicioRagNoDisponible
    try:
        nombre_modulo, nombre_fabrica = factory_path.split(":")
        if not nombre_modulo.startswith("willakuy_rag."):
            raise ValueError("La fabrica debe pertenecer al paquete RAG")
        contrato = import_module("willakuy_rag.retrieval")
        fabrica = getattr(import_module(nombre_modulo), nombre_fabrica)
        retriever = fabrica()
        error = contrato.RagUnavailableError
        if (
            not all(
                inspect.iscoroutinefunction(getattr(retriever, metodo, None))
                for metodo in ("preparar", "comprobar_disponibilidad", "buscar")
            )
            or not inspect.isclass(error)
            or not issubclass(error, Exception)
        ):
            raise TypeError("Proveedor incompatible")
        return ProveedorRag(retriever, error)
    except Exception:
        # Ni rutas, credenciales ni mensajes del modelo pasan a HTTP.
        raise ServicioRagNoDisponible from None


class CicloDocumental:
    """Un intento por lifespan. Solo la tarea de arranque publica el proveedor."""

    def __init__(self, factory_path: str | None):
        self.factory_path = factory_path
        self.estado = "preparando"
        self.proveedor: ProveedorRag | None = None
        self.tarea: asyncio.Task | None = None

    def iniciar(self) -> None:
        if self.tarea is None and self.estado == "preparando":
            self.tarea = asyncio.create_task(self._preparar(), name="preparacion-documental")

    async def _preparar(self) -> None:
        if self.estado == "cerrando":
            return
        try:
            proveedor = await asyncio.to_thread(cargar_proveedor, self.factory_path)
            await proveedor.retriever.preparar()
        except Exception:
            # No conservar excepciones ni publicar un proveedor parcialmente listo.
            if self.estado != "cerrando":
                self.estado = "fallido"
        else:
            if self.estado != "cerrando":
                self.proveedor = proveedor
                self.estado = "listo"

    def obtener(self) -> ProveedorRag:
        if self.estado != "listo" or self.proveedor is None:
            raise ServicioRagNoDisponible
        return self.proveedor

    async def cerrar(self) -> None:
        self.estado = "cerrando"
        # Cancelar un await no detiene el hilo de carga. Esperarlo antes de liberar
        # recursos evita publicar tarde y deja observado todo fallo de preparación.
        if self.tarea is not None:
            await asyncio.shield(self.tarea)
        self.proveedor = None


async def comprobar_disponibilidad(proveedor: ProveedorRag) -> None:
    try:
        await proveedor.retriever.comprobar_disponibilidad()
    except Exception:
        raise ServicioRagNoDisponible from None


async def buscar(proveedor: ProveedorRag, consulta: str, limite: int) -> list[Fragmento]:
    try:
        resultados = await proveedor.retriever.buscar(consulta, limite=limite)
    except proveedor.error_no_disponible:
        raise ServicioRagNoDisponible from None
    # ValueError de entrada se deja al adaptador HTTP. Un error de salida es
    # indisponibilidad del proveedor, nunca una consulta exitosa vacia.
    try:
        fragmentos = TypeAdapter(list[Fragmento]).validate_python(resultados, strict=True)
        if len(fragmentos) > limite:
            raise ValueError("El proveedor excedio el limite")
        return fragmentos
    except (ValidationError, ValueError):
        raise ServicioRagNoDisponible from None

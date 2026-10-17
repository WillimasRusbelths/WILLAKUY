import inspect
from dataclasses import dataclass
from importlib import import_module
from typing import Protocol

from pydantic import TypeAdapter, ValidationError

from willakuy_backend.schemas import Fragmento


class Retriever(Protocol):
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
            not callable(getattr(retriever, "buscar", None))
            or not inspect.isclass(error)
            or not issubclass(error, Exception)
        ):
            raise TypeError("Proveedor incompatible")
        return ProveedorRag(retriever, error)
    except Exception:
        # Ni rutas, credenciales ni mensajes del modelo pasan a HTTP.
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

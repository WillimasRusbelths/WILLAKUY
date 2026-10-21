"""Contrato interno de consultas SQL; independiente del transporte HTTP."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from willakuy_backend.schemas import Catalogos, ListadoPlazas, Plaza


class ModeloInterno(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class SolicitudCatalogos(ModeloInterno):
    operacion: Literal["catalogos"]


class SolicitudListado(ModeloInterno):
    operacion: Literal["listar"]
    ugel: str | None = Field(default=None, max_length=200)
    pagina: int = Field(default=1, ge=1, le=1000)


class SolicitudDetalle(ModeloInterno):
    operacion: Literal["detalle"]
    id: str = Field(min_length=1, max_length=200)


SolicitudConsulta = Annotated[
    SolicitudCatalogos | SolicitudListado | SolicitudDetalle, Field(discriminator="operacion")
]
SOLICITUD = TypeAdapter(SolicitudConsulta)

CodigoError = Literal[
    "ENTRADA_INVALIDA",
    "HERRAMIENTA_DESHABILITADA",
    "NO_ENCONTRADO",
    "TIEMPO_AGOTADO",
    "SERVICIO_NO_DISPONIBLE",
    "ERROR_INTERNO",
]


class DetalleError(ModeloInterno):
    codigo: CodigoError
    mensaje: str


class ResultadoBase(ModeloInterno):
    version: Literal["1"] = "1"
    origen: Literal["SQL"] = "SQL"
    id_solicitud: UUID


class ExitoCatalogos(ResultadoBase):
    ok: Literal[True] = True
    operacion: Literal["catalogos"] = "catalogos"
    datos: Catalogos


class ExitoListado(ResultadoBase):
    ok: Literal[True] = True
    operacion: Literal["listar"] = "listar"
    datos: ListadoPlazas


class ExitoDetalle(ResultadoBase):
    ok: Literal[True] = True
    operacion: Literal["detalle"] = "detalle"
    datos: Plaza


ExitoConsulta = Annotated[
    ExitoCatalogos | ExitoListado | ExitoDetalle, Field(discriminator="operacion")
]


class ErrorConsulta(ResultadoBase):
    ok: Literal[False] = False
    error: DetalleError


ResultadoConsulta = Annotated[ExitoConsulta | ErrorConsulta, Field(discriminator="ok")]
RESULTADO = TypeAdapter(ResultadoConsulta)

"""Servicio H2 sin transporte, pool propio, reintentos ni generación de datos."""

from typing import Annotated, Literal, Protocol

from pydantic import Field

from willakuy_backend.asistente_plazas.interpretacion import interpretar, validar_consulta
from willakuy_backend.asistente_sql_schemas import (
    ErrorConsulta,
    ExitoCatalogos,
    ExitoListado,
    ModeloInterno,
    ResultadoConsulta,
)
from willakuy_backend.schemas import Catalogos, ListadoPlazas, Plaza


class HerramientaSql(Protocol):
    async def ejecutar(self, solicitud: dict[str, object]) -> ResultadoConsulta: ...


class ConsultaNoSoportada(ModeloInterno):
    consulta: str
    estado: Literal["no_soportada"] = "no_soportada"


class ConsultaResultado(ModeloInterno):
    consulta: str
    estado: Literal["resultado"] = "resultado"
    origen: Literal["SQL"] = "SQL"


class ResultadoCatalogos(ConsultaResultado):
    operacion: Literal["catalogos"] = "catalogos"
    datos: Catalogos


class ResultadoListado(ConsultaResultado):
    operacion: Literal["listar"] = "listar"
    datos: ListadoPlazas


class ResultadoDetalle(ConsultaResultado):
    operacion: Literal["detalle"] = "detalle"
    datos: Plaza


ConsultaResuelta = Annotated[
    ResultadoCatalogos | ResultadoListado | ResultadoDetalle, Field(discriminator="operacion")
]
RespuestaAsistente = ConsultaResuelta | ConsultaNoSoportada | ErrorConsulta


class ServicioAsistentePlazas:
    """Recibe la herramienta ya configurada por el dueño del Engine compartido.

    El adaptador HTTP valida su cuerpo y traduce ErrorConsulta a su sobre/estado
    HTTP. Aquí los errores SQL conservan código, mensaje e ID sin alteraciones.
    Los errores inesperados y la cancelación se propagan al llamador.
    """

    def __init__(self, herramienta: HerramientaSql):
        self._herramienta = herramienta

    async def consultar(self, consulta: str) -> RespuestaAsistente:
        texto = validar_consulta(consulta)
        solicitud = interpretar(texto)
        if solicitud is None:
            return ConsultaNoSoportada(consulta=texto)
        resultado = await self._herramienta.ejecutar(solicitud.model_dump())
        if isinstance(resultado, ErrorConsulta):
            return resultado
        if isinstance(resultado, ExitoCatalogos):
            return ResultadoCatalogos(
                consulta=texto, origen=resultado.origen, datos=resultado.datos
            )
        if isinstance(resultado, ExitoListado):
            return ResultadoListado(consulta=texto, origen=resultado.origen, datos=resultado.datos)
        return ResultadoDetalle(consulta=texto, origen=resultado.origen, datos=resultado.datos)

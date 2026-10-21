"""Herramienta interna de plazas: argumentos cerrados, SQL de solo lectura."""

import asyncio
from uuid import UUID, uuid4

from pydantic import ValidationError
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError, SQLAlchemyError
from sqlalchemy.orm import Session

from willakuy_backend import plazas
from willakuy_backend.asistente_sql_schemas import (
    SOLICITUD,
    CodigoError,
    DetalleError,
    ErrorConsulta,
    ExitoCatalogos,
    ExitoDetalle,
    ExitoListado,
    ResultadoConsulta,
    SolicitudCatalogos,
    SolicitudConsulta,
    SolicitudListado,
)
from willakuy_backend.config import AsistenteSqlSettings

MENSAJES: dict[CodigoError, str] = {
    "ENTRADA_INVALIDA": "Revise la operacion y los argumentos permitidos.",
    "HERRAMIENTA_DESHABILITADA": "La herramienta de consultas esta deshabilitada.",
    "NO_ENCONTRADO": "Plaza no encontrada.",
    "TIEMPO_AGOTADO": "La consulta excedio el tiempo permitido.",
    "SERVICIO_NO_DISPONIBLE": "Consulta temporalmente no disponible.",
    "ERROR_INTERNO": "No se pudo completar la consulta.",
}


def _error(identificador: UUID, codigo: CodigoError) -> ErrorConsulta:
    return ErrorConsulta(
        id_solicitud=identificador, error=DetalleError(codigo=codigo, mensaje=MENSAJES[codigo])
    )


class HerramientaSqlAsistente:
    """Consume un Engine del llamador; no lo dispone ni cambia su configuracion."""

    def __init__(self, engine: Engine, settings: AsistenteSqlSettings | None = None):
        if engine.dialect.name != "postgresql":
            raise ValueError("La herramienta requiere un Engine PostgreSQL.")
        self._engine = engine
        self._settings = settings if settings is not None else AsistenteSqlSettings.from_env()

    async def ejecutar(self, solicitud: dict[str, object]) -> ResultadoConsulta:
        """Valida antes de conectar y devuelve un modelo de resultado versionado."""
        identificador = uuid4()
        if type(solicitud) is not dict:
            return _error(identificador, "ENTRADA_INVALIDA")
        try:
            argumentos = SOLICITUD.validate_python(solicitud)
        except ValidationError:
            return _error(identificador, "ENTRADA_INVALIDA")
        if not self._settings.habilitado:
            return _error(identificador, "HERRAMIENTA_DESHABILITADA")
        # Session y transaccion se crean dentro del hilo; no cruzan el event loop.
        return await asyncio.to_thread(self._consultar, argumentos, identificador)

    def _consultar(self, solicitud: SolicitudConsulta, identificador: UUID) -> ResultadoConsulta:
        try:
            with Session(self._engine) as session, session.begin():
                session.execute(text("SET TRANSACTION READ ONLY"))
                session.execute(
                    text("SELECT set_config('statement_timeout', :timeout, true)"),
                    {"timeout": str(self._settings.statement_timeout_ms)},
                )
                # No se aceptan fecha ni consulta SQL desde la solicitud.
                if isinstance(solicitud, SolicitudCatalogos):
                    return ExitoCatalogos(
                        id_solicitud=identificador, datos=plazas.catalogos(session)
                    )
                hoy = plazas.hoy_lima()
                if isinstance(solicitud, SolicitudListado):
                    return ExitoListado(
                        id_solicitud=identificador,
                        datos=plazas.listar(session, hoy, solicitud.ugel, solicitud.pagina),
                    )
                detalle = plazas.detalle(session, hoy, solicitud.id)
                if detalle is None:
                    return _error(identificador, "NO_ENCONTRADO")
                return ExitoDetalle(id_solicitud=identificador, datos=detalle)
        except DBAPIError as error:
            # Los mensajes del driver pueden contener SQL/parametros/credenciales.
            codigo = (
                "TIEMPO_AGOTADO"
                if getattr(error.orig, "sqlstate", None) == "57014"
                else "SERVICIO_NO_DISPONIBLE"
            )
            return _error(identificador, codigo)
        except SQLAlchemyError:
            return _error(identificador, "SERVICIO_NO_DISPONIBLE")
        except Exception:
            # No registrar argumentos ni traceback; el UUID permite correlacionar.
            return _error(identificador, "ERROR_INTERNO")

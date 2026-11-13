from collections.abc import Callable, Iterator
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Path, Query, Request
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from willakuy_backend import plazas, rag
from willakuy_backend.asistente_plazas.servicio import ServicioAsistentePlazas
from willakuy_backend.asistente_plazas_http import router as asistente_plazas_router
from willakuy_backend.asistente_sql import HerramientaSqlAsistente
from willakuy_backend.config import AsistenteSqlSettings, Settings
from willakuy_backend.schemas import (
    BusquedaDocumental,
    Catalogos,
    Consulta,
    Error,
    Limite,
    ListadoPlazas,
    Pagina,
    Plaza,
    Salud,
)


def get_session(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine) as session:
        yield session


def get_rag_loader(request: Request) -> Callable[[], rag.ProveedorRag]:
    # Devolver una función conserva la validación de entrada antes del estado;
    # ningún GET crea proveedores, prepara pesos ni espera la tarea de arranque.
    return request.app.state.documental.obtener


def no_repetidos(request: Request) -> None:
    if any(len(request.query_params.getlist(k)) > 1 for k in request.query_params):
        raise HTTPException(422)


def error_json(request: Request, status: int, codigo: str, mensaje: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content=Error(
            codigo=codigo, mensaje=mensaje, id_solicitud=request.state.id_solicitud
        ).model_dump(),
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        settings_sql = AsistenteSqlSettings.from_env()
        app.state.engine = create_engine(
            settings.database_url, pool_pre_ping=True, connect_args={"connect_timeout": 3}
        )
        try:
            app.state.asistente_plazas = ServicioAsistentePlazas(
                HerramientaSqlAsistente(app.state.engine, settings_sql)
            )
            app.state.documental = rag.CicloDocumental(settings.rag_factory)
            app.state.documental.iniciar()
            try:
                yield
            finally:
                await app.state.documental.cerrar()
        finally:
            app.state.engine.dispose()

    app = FastAPI(
        title="WILLAKUY API - consulta y disponibilidad documental",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.settings = settings
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(settings.cors_origins),
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type"],
        )

    @app.middleware("http")
    async def solicitud(request: Request, call_next):
        request.state.id_solicitud = str(uuid4())
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.id_solicitud
        return response

    @app.exception_handler(RequestValidationError)
    async def entrada_invalida(request: Request, _exc: RequestValidationError):
        return error_json(request, 422, "ENTRADA_INVALIDA", "Revise los parametros de entrada.")

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        if exc.status_code == 422:
            return await entrada_invalida(request, exc)
        if exc.status_code == 404:
            return error_json(request, 404, "NO_ENCONTRADO", "Recurso no encontrado.")
        return error_json(request, exc.status_code, "ERROR_HTTP", "Solicitud no permitida.")

    async def no_disponible(request: Request, _exc: Exception):
        return error_json(
            request, 503, "SERVICIO_NO_DISPONIBLE", "Servicio temporalmente no disponible."
        )

    app.add_exception_handler(SQLAlchemyError, no_disponible)
    app.add_exception_handler(rag.ServicioRagNoDisponible, no_disponible)
    app.add_exception_handler(ResponseValidationError, no_disponible)

    @app.exception_handler(Exception)
    async def inesperado(request: Request, _exc: Exception):
        return error_json(request, 500, "ERROR_INTERNO", "No se pudo procesar la solicitud.")

    errores = {503: {"model": Error}}
    validacion = {**errores, 422: {"model": Error}}
    session_dep = Annotated[Session, Depends(get_session)]

    @app.get(
        "/api/v1/salud", response_model=Salud, responses=validacion, operation_id="consultarSalud"
    )
    def salud(session: session_dep, _validacion=Depends(no_repetidos)):
        session.execute(text("SELECT 1"))
        return Salud()

    @app.get(
        "/api/v1/catalogos",
        response_model=Catalogos,
        responses=validacion,
        operation_id="consultarCatalogos",
    )
    def catalogos(session: session_dep, _validacion=Depends(no_repetidos)):
        return plazas.catalogos(session)

    @app.get(
        "/api/v1/plazas",
        response_model=ListadoPlazas,
        responses=validacion,
        operation_id="listarPlazas",
    )
    def listar(
        session: session_dep,
        ugel: Annotated[str | None, Query()] = None,
        pagina: Annotated[Pagina, Query()] = 1,
        hoy: date = Depends(plazas.hoy_lima),
        _validacion=Depends(no_repetidos),
    ):
        return plazas.listar(session, hoy, ugel, pagina)

    @app.get(
        "/api/v1/plazas/{id}",
        response_model=Plaza,
        responses={**validacion, 404: {"model": Error}},
        operation_id="detallePlaza",
    )
    def detalle(
        id: Annotated[str, Path(min_length=1)],
        session: session_dep,
        hoy: date = Depends(plazas.hoy_lima),
        _validacion=Depends(no_repetidos),
    ):
        plaza = plazas.detalle(session, hoy, id)
        if plaza is None:
            raise HTTPException(404)
        return plaza

    @app.get(
        "/api/v1/documentos/disponibilidad",
        response_model=Salud,
        responses=validacion,
        operation_id="consultarDisponibilidadDocumental",
    )
    async def disponibilidad_documental(
        cargar: Annotated[Callable[[], rag.ProveedorRag], Depends(get_rag_loader)],
        _validacion=Depends(no_repetidos),
    ):
        await rag.comprobar_disponibilidad(cargar())
        return Salud()

    @app.get(
        "/api/v1/documentos/buscar",
        response_model=BusquedaDocumental,
        responses=validacion,
        operation_id="buscarDocumentos",
    )
    async def documentos(
        q: Annotated[Consulta, Query()],
        cargar: Annotated[Callable[[], rag.ProveedorRag], Depends(get_rag_loader)],
        limite: Annotated[Limite, Query()] = 5,
        _validacion=Depends(no_repetidos),
    ):
        # Validación HTTP antes de obtener el proveedor ya preparado.
        try:
            proveedor = cargar()
            resultados = await rag.buscar(proveedor, q, limite)
        except ValueError:
            raise HTTPException(422) from None
        return BusquedaDocumental(consulta=q, resultados=resultados)

    app.include_router(asistente_plazas_router)
    return app

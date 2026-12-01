from collections.abc import Callable, Iterator
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, HTTPException, Path, Query, Request, Response
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from willakuy_backend import avisos, catalogo_publicaciones, plazas, rag, respuestas, seguimientos
from willakuy_backend.admin.rutas import crear_router as crear_router_admin
from willakuy_backend.config import Settings
from willakuy_backend.schemas import (
    AlcanceSeguimiento,
    AnioCatalogo,
    Aviso,
    AvisoId,
    BusquedaDocumental,
    Catalogos,
    Consulta,
    ConsultaCatalogo,
    DocumentoId,
    Error,
    ErrorGeneracion,
    EtiquetaCatalogo,
    FichaPublicacion,
    Instalacion,
    Limite,
    ListadoAvisos,
    ListadoPlazas,
    ListadoSeguimientos,
    OpcionesPublicaciones,
    Pagina,
    PaginaCatalogo,
    PaginaPublicaciones,
    Plaza,
    PublicacionId,
    RespuestaDocumental,
    Salud,
    Seguimiento,
    SolicitudInstalacion,
    SolicitudRespuesta,
    VersionDocumento,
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


def error_json(
    request: Request, status: int, codigo: str, mensaje: str, headers: dict | None = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content=Error(
            codigo=codigo, mensaje=mensaje, id_solicitud=request.state.id_solicitud
        ).model_dump(),
        headers=headers,
    )


def credencial_presentada(request: Request) -> str | None:
    """Android envía la cabecera Bearer; la web, la cookie HttpOnly del mismo sitio."""
    autorizacion = request.headers.get("authorization")
    if autorizacion is not None:
        esquema, _, valor = autorizacion.partition(" ")
        return valor if esquema.lower() == "bearer" and valor else ""
    return request.cookies.get(seguimientos.COOKIE)


def instalacion_actual(request: Request, session: Annotated[Session, Depends(get_session)]):
    instalacion = seguimientos.autenticar(session, credencial_presentada(request))
    if instalacion is None:
        raise HTTPException(401)
    return instalacion


def create_app(
    settings: Settings | None = None,
    *,
    respuesta_factory: Callable[[], respuestas.ServicioRespuesta] | None = None,
) -> FastAPI:
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.engine = create_engine(
            settings.database_url, pool_pre_ping=True, connect_args={"connect_timeout": 3}
        )
        app.state.documental = rag.CicloDocumental(settings.rag_factory)
        app.state.documental.iniciar()
        app.state.generacion = respuestas.CicloRespuesta(
            respuesta_factory if settings.llm_enabled else None
        )
        app.state.generacion.iniciar()
        try:
            yield
        finally:
            try:
                await app.state.generacion.cerrar()
            finally:
                try:
                    await app.state.documental.cerrar()
                finally:
                    app.state.engine.dispose()

    app = FastAPI(
        title="WILLAKUY API - consulta y disponibilidad documental",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.settings = settings
    if settings.admin_google_cliente is not None:
        app.include_router(crear_router_admin())
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(settings.cors_origins),
            allow_methods=["GET", "POST", "PUT", "DELETE"],
            allow_headers=["Content-Type", "Authorization"],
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
        if exc.status_code == 401:
            return error_json(
                request,
                401,
                "CREDENCIAL_INVALIDA",
                "Registre la instalacion o presente una credencial vigente.",
                {"WWW-Authenticate": "Bearer"},
            )
        return error_json(request, exc.status_code, "ERROR_HTTP", "Solicitud no permitida.")

    async def no_disponible(request: Request, _exc: Exception):
        return error_json(
            request, 503, "SERVICIO_NO_DISPONIBLE", "Servicio temporalmente no disponible."
        )

    app.add_exception_handler(SQLAlchemyError, no_disponible)
    app.add_exception_handler(rag.ServicioRagNoDisponible, no_disponible)
    app.add_exception_handler(ResponseValidationError, no_disponible)

    @app.exception_handler(respuestas.FalloGeneracion)
    async def fallo_generacion(request: Request, exc: respuestas.FalloGeneracion):
        codigo, mensaje = {
            429: ("GENERACION_OCUPADA", "Ya hay una generacion en curso. Intente nuevamente."),
            503: ("GENERACION_NO_DISPONIBLE", "Generacion temporalmente no disponible."),
            504: ("GENERACION_AGOTADA", "Se agoto el tiempo de generacion."),
        }[exc.status]
        return JSONResponse(
            status_code=exc.status,
            content=ErrorGeneracion(
                codigo=codigo,
                mensaje=mensaje,
                id_solicitud=request.state.id_solicitud,
                fuentes=exc.fuentes,
            ).model_dump(),
        )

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
        "/api/v1/publicaciones",
        response_model=PaginaPublicaciones,
        responses=validacion,
        operation_id="listarPublicaciones",
    )
    def listar_publicaciones(
        session: session_dep,
        q: Annotated[ConsultaCatalogo | None, Query()] = None,
        tipo: Annotated[EtiquetaCatalogo | None, Query()] = None,
        anio: Annotated[AnioCatalogo | None, Query()] = None,
        ugel: Annotated[EtiquetaCatalogo | None, Query()] = None,
        pagina: Annotated[PaginaCatalogo, Query()] = 1,
        _validacion=Depends(no_repetidos),
    ):
        return catalogo_publicaciones.listar(
            session, settings.rag_corpus, q=q, tipo=tipo, anio=anio, ugel=ugel, pagina=pagina
        )

    @app.get(
        "/api/v1/publicaciones/opciones",
        response_model=OpcionesPublicaciones,
        responses=validacion,
        operation_id="consultarOpcionesPublicaciones",
    )
    def opciones_publicaciones(session: session_dep, _validacion=Depends(no_repetidos)):
        return catalogo_publicaciones.opciones(session, settings.rag_corpus)

    @app.get(
        "/api/v1/publicaciones/desde-documento",
        response_model=FichaPublicacion,
        responses={**validacion, 404: {"model": Error}},
        operation_id="encontrarPublicacionDesdeDocumento",
    )
    def publicacion_desde_documento(
        session: session_dep,
        documento_id: Annotated[DocumentoId, Query()],
        version: Annotated[VersionDocumento, Query()],
        _validacion=Depends(no_repetidos),
    ):
        ficha = catalogo_publicaciones.desde_documento(
            session, settings.rag_corpus, documento_id, version
        )
        if ficha is None:
            raise HTTPException(404)
        return ficha

    @app.get(
        "/api/v1/publicaciones/{publicacion_id}",
        response_model=FichaPublicacion,
        responses={**validacion, 404: {"model": Error}},
        operation_id="consultarPublicacion",
    )
    def detalle_publicacion(
        session: session_dep,
        publicacion_id: Annotated[PublicacionId, Path()],
        _validacion=Depends(no_repetidos),
    ):
        ficha = catalogo_publicaciones.detalle(session, settings.rag_corpus, publicacion_id)
        if ficha is None:
            raise HTTPException(404)
        return ficha

    instalacion_dep = Annotated[UUID, Depends(instalacion_actual)]
    autenticado = {**validacion, 401: {"model": Error}}
    ruta_seguimiento = "/api/v1/seguimientos/{alcance}/{publicacion_id}"

    @app.post(
        "/api/v1/instalaciones",
        status_code=201,
        response_model=Instalacion,
        response_model_exclude_none=True,
        responses=validacion,
        operation_id="registrarInstalacion",
    )
    def registrar_instalacion(
        entrada: SolicitudInstalacion, request: Request, response: Response, session: session_dep
    ):
        if request.query_params:
            raise HTTPException(422)
        credencial = seguimientos.registrar_instalacion(session)
        response.headers["Cache-Control"] = "no-store"
        if entrada.transporte == "cabecera":
            return Instalacion(transporte="cabecera", credencial=credencial)
        response.set_cookie(
            seguimientos.COOKIE,
            credencial,
            max_age=400 * 24 * 3600,
            path="/api/v1",
            secure=True,
            httponly=True,
            samesite="strict",
        )
        return Instalacion(transporte="cookie")

    @app.get(
        "/api/v1/seguimientos",
        response_model=ListadoSeguimientos,
        responses=autenticado,
        operation_id="listarSeguimientos",
    )
    def listar_seguimientos(
        session: session_dep, instalacion: instalacion_dep, _validacion=Depends(no_repetidos)
    ):
        return seguimientos.listar(session, settings.rag_corpus, instalacion)

    @app.put(
        ruta_seguimiento,
        response_model=Seguimiento,
        responses={**autenticado, 201: {"model": Seguimiento}, 404: {"model": Error}},
        operation_id="seguirPublicacion",
    )
    def seguir_publicacion(
        alcance: Annotated[AlcanceSeguimiento, Path()],
        publicacion_id: Annotated[PublicacionId, Path()],
        request: Request,
        response: Response,
        session: session_dep,
        instalacion: instalacion_dep,
    ):
        if request.query_params:
            raise HTTPException(422)
        resultado = seguimientos.seguir(
            session, settings.rag_corpus, instalacion, publicacion_id, alcance
        )
        if resultado is None:
            raise HTTPException(404)
        seguimiento, nuevo = resultado
        response.status_code = 201 if nuevo else 200
        return seguimiento

    @app.delete(
        ruta_seguimiento,
        status_code=204,
        response_class=Response,
        responses=autenticado,
        operation_id="dejarDeSeguirPublicacion",
    )
    def dejar_de_seguir(
        alcance: Annotated[AlcanceSeguimiento, Path()],
        publicacion_id: Annotated[PublicacionId, Path()],
        request: Request,
        session: session_dep,
        instalacion: instalacion_dep,
    ):
        if request.query_params:
            raise HTTPException(422)
        seguimientos.dejar_de_seguir(
            session, settings.rag_corpus, instalacion, publicacion_id, alcance
        )
        return Response(status_code=204)

    @app.get(
        "/api/v1/avisos",
        response_model=ListadoAvisos,
        responses=autenticado,
        operation_id="listarAvisos",
    )
    def listar_avisos(
        session: session_dep,
        instalacion: instalacion_dep,
        pagina: Annotated[PaginaCatalogo, Query()] = 1,
        _validacion=Depends(no_repetidos),
    ):
        return avisos.listar(session, settings.rag_corpus, instalacion, pagina)

    @app.put(
        "/api/v1/avisos/{aviso_id}/lectura",
        response_model=Aviso,
        responses={**autenticado, 404: {"model": Error}},
        operation_id="marcarAvisoLeido",
    )
    def marcar_aviso_leido(
        aviso_id: Annotated[AvisoId, Path()],
        request: Request,
        session: session_dep,
        instalacion: instalacion_dep,
    ):
        if request.query_params:
            raise HTTPException(422)
        aviso = avisos.marcar_leido(session, settings.rag_corpus, instalacion, aviso_id)
        if aviso is None:
            raise HTTPException(404)
        return aviso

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

    @app.post(
        "/api/v1/documentos/responder",
        response_model=RespuestaDocumental,
        responses={
            422: {"model": Error},
            **{c: {"model": ErrorGeneracion} for c in (429, 503, 504)},
        },
        operation_id="responder_documentos",
    )
    async def responder_documentos(
        entrada: SolicitudRespuesta,
        request: Request,
        cargar: Annotated[Callable[[], rag.ProveedorRag], Depends(get_rag_loader)],
    ):
        if request.query_params:
            raise HTTPException(422)
        return await request.app.state.generacion.responder(cargar, entrada.consulta)

    return app

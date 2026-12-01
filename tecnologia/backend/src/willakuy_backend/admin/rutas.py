from collections.abc import Callable
from datetime import UTC, datetime
from hmac import compare_digest
from threading import BoundedSemaphore
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Header, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from . import accesos, identidad, sesiones

PREFIJO = "/api/v1/admin"
COOKIE_SESION = "willakuy_admin"
COOKIE_DESAFIO = "willakuy_admin_desafio"
OPCIONES_COOKIE = {"secure": True, "httponly": True, "samesite": "strict", "path": PREFIJO}


class ErrorAdmin(Exception):
    def __init__(self, estado: int, codigo: str):
        self.estado = estado
        self.codigo = codigo


class RutaAdmin(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def manejar(request: Request):
            try:
                respuesta = await handler(request)
            except ErrorAdmin as exc:
                respuesta = self.error(request, exc.estado, exc.codigo)
            except RequestValidationError:
                respuesta = self.error(request, 422, "entrada_invalida")
            except (SQLAlchemyError, identidad.GoogleNoDisponible):
                respuesta = self.error(request, 503, "servicio_no_disponible")
            respuesta.headers["Cache-Control"] = "no-store"
            return respuesta

        return manejar

    @staticmethod
    def error(request: Request, estado: int, codigo: str) -> JSONResponse:
        return JSONResponse(
            {"codigo": codigo, "id_solicitud": request.state.id_solicitud},
            status_code=estado,
            headers={"Retry-After": "1"} if estado == 429 else None,
        )


class Credencial(BaseModel):
    model_config = ConfigDict(extra="forbid")

    credential: str = Field(min_length=1, max_length=8192, repr=False)
    desafio_id: UUID


class Autorizar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    correo: str = Field(min_length=3, max_length=254)
    confirmar: Literal[True]


class Revocar(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    motivo: str = Field(min_length=1, max_length=500)
    confirmar: Literal[True]


Pagina = Annotated[int, Query(ge=1, le=100_000_000)]


def comprobar_origen(request: Request) -> None:
    if request.headers.getlist("origin") != [request.app.state.settings.admin_origen]:
        raise ErrorAdmin(403, "origen_invalido")


def comprobar_csrf(request: Request, secreto: str) -> None:
    recibido = request.headers.getlist("x-csrf-token")
    if len(recibido) != 1 or not compare_digest(
        recibido[0].encode(), sesiones.csrf(secreto).encode()
    ):
        raise ErrorAdmin(403, "csrf_invalido")


def sesion_actual(
    request: Request,
    db: Session,
    ahora: datetime,
    *,
    mutacion: bool = False,
    bloquear_accesos: bool = False,
):
    secreto = request.cookies.get(COOKIE_SESION)
    if not secreto:
        raise ErrorAdmin(401, "sesion_requerida")
    if mutacion:
        comprobar_origen(request)
        comprobar_csrf(request, secreto)
    if bloquear_accesos:
        sesiones.bloquear_accesos(db)
        ahora = datetime.now(UTC)
    actual = sesiones.obtener_sesion(db, secreto, ahora)
    if actual is None:
        raise ErrorAdmin(401, "sesion_vencida")
    return secreto, actual


def instante(fecha: datetime) -> str:
    return fecha.astimezone(UTC).isoformat().replace("+00:00", "Z")


def paginacion(pagina, items, total):
    return {"pagina": pagina, "tamano": accesos.TAMANO, "items": items, "total": total}


def pendiente(fila):
    return {
        "id": str(fila["id"]),
        "correo": fila["correo"],
        "autorizado_en": instante(fila["autorizado_en"]),
    }


def actor_reciente(request: Request, db: Session, ahora: datetime):
    # El alta, la primera vinculación y la revocación usan el mismo orden de lock.
    secreto, actor = sesion_actual(request, db, ahora, mutacion=True, bloquear_accesos=True)
    ahora = datetime.now(UTC)
    if ahora - actor["reautenticada_en"] >= sesiones.PLAZO_REAUTENTICACION:
        raise ErrorAdmin(403, "reautenticacion_requerida")
    sesiones.actualizar_sesion(db, secreto, ahora)
    return actor["id"]


def datos_sesion(acceso, secreto, creada, actividad, reautenticada, ahora):
    vence = min(creada + sesiones.PLAZO_SESION, actividad + sesiones.PLAZO_INACTIVIDAD)
    return {
        "administrador_id": str(acceso["id"]),
        "correo": acceso["correo"],
        "csrf_token": sesiones.csrf(secreto),
        "vence_en": instante(vence),
        "requiere_reautenticacion": ahora - reautenticada >= sesiones.PLAZO_REAUTENTICACION,
    }


def crear_router(
    verificar: Callable[[str, str, str], identidad.IdentidadGoogle] = identidad.verificar,
) -> APIRouter:
    router = APIRouter(prefix=PREFIJO, route_class=RutaAdmin, include_in_schema=False)
    verificaciones = BoundedSemaphore(8)

    def comprobar_google(request: Request, datos: Credencial):
        comprobar_origen(request)
        desafio = request.cookies.get(COOKIE_DESAFIO)
        if not desafio:
            raise ErrorAdmin(401, "credencial_invalida")
        comprobar_csrf(request, desafio)
        if not verificaciones.acquire(blocking=False):
            raise ErrorAdmin(429, "limite_temporal")
        try:
            # Confirmar antes de la red para impedir repetir el mismo nonce.
            with Session(request.app.state.engine) as db, db.begin():
                if not sesiones.consumir_desafio(db, datos.desafio_id, desafio, datetime.now(UTC)):
                    raise ErrorAdmin(401, "credencial_invalida")
            return verificar(
                datos.credential,
                request.app.state.settings.admin_google_cliente,
                sesiones.nonce(desafio),
            )
        except identidad.CredencialInvalida:
            raise ErrorAdmin(401, "credencial_invalida") from None
        finally:
            verificaciones.release()

    @router.get("/sesion/desafio")
    def emitir_desafio(request: Request, response: Response):
        if request.headers.get("sec-fetch-site") in {"cross-site", "same-site"}:
            raise ErrorAdmin(403, "origen_invalido")
        with Session(request.app.state.engine) as db, db.begin():
            identificador, secreto, vence = sesiones.crear_desafio(db, datetime.now(UTC))
        response.set_cookie(
            COOKIE_DESAFIO,
            secreto,
            max_age=int(sesiones.PLAZO_DESAFIO.total_seconds()),
            **OPCIONES_COOKIE,
        )
        return {
            "desafio_id": str(identificador),
            "nonce": sesiones.nonce(secreto),
            "csrf_token": sesiones.csrf(secreto),
            "vence_en": instante(vence),
        }

    def responder_autenticacion(response, acceso, secreto, ahora):
        response.set_cookie(
            COOKIE_SESION,
            secreto,
            max_age=int(sesiones.PLAZO_SESION.total_seconds()),
            **OPCIONES_COOKIE,
        )
        response.delete_cookie(COOKIE_DESAFIO, **OPCIONES_COOKIE)
        return datos_sesion(acceso, secreto, ahora, ahora, ahora, ahora)

    @router.post("/sesion/google")
    def iniciar(request: Request, response: Response, datos: Credencial):
        comprobada = comprobar_google(request, datos)
        ahora = datetime.now(UTC)
        with Session(request.app.state.engine) as db, db.begin():
            acceso = sesiones.vincular(db, comprobada, ahora)
            if acceso is None:
                raise ErrorAdmin(403, "acceso_denegado")
            anterior = request.cookies.get(COOKIE_SESION)
            if anterior:
                sesiones.eliminar_sesion(db, anterior)
            secreto = sesiones.crear_sesion(db, acceso["id"], ahora)
        return responder_autenticacion(response, acceso, secreto, ahora)

    @router.get("/sesion")
    def consultar(request: Request):
        ahora = datetime.now(UTC)
        with Session(request.app.state.engine) as db, db.begin():
            secreto, acceso = sesion_actual(request, db, ahora)
            actividad = max(acceso["actividad_en"], ahora)
            sesiones.actualizar_sesion(db, secreto, actividad)
        return datos_sesion(
            acceso, secreto, acceso["creada_en"], actividad, acceso["reautenticada_en"], ahora
        )

    @router.post("/sesion/cerrar", status_code=204)
    def cerrar(request: Request, response: Response):
        with Session(request.app.state.engine) as db, db.begin():
            secreto, _ = sesion_actual(request, db, datetime.now(UTC), mutacion=True)
            sesiones.eliminar_sesion(db, secreto)
        response.delete_cookie(COOKIE_SESION, **OPCIONES_COOKIE)

    @router.post("/sesion/reauth")
    def reautenticar(request: Request, response: Response, datos: Credencial):
        if not request.cookies.get(COOKIE_SESION):
            raise ErrorAdmin(401, "sesion_requerida")
        comprobada = comprobar_google(request, datos)
        ahora = datetime.now(UTC)
        with Session(request.app.state.engine) as db, db.begin():
            anterior, acceso = sesion_actual(request, db, ahora)
            if comprobada.sub != acceso["google_sub"]:
                raise ErrorAdmin(403, "acceso_denegado")
            sesiones.eliminar_sesion(db, anterior)
            secreto = sesiones.crear_sesion(db, acceso["id"], ahora)
        return responder_autenticacion(response, acceso, secreto, ahora)

    @router.get("/administradores")
    def listar_administradores(request: Request, pagina: Pagina = 1):
        ahora = datetime.now(UTC)
        with Session(request.app.state.engine) as db, db.begin():
            secreto, _ = sesion_actual(request, db, ahora)
            filas, total = accesos.listar(db, pagina)
            sesiones.actualizar_sesion(db, secreto, ahora)
        items = [
            {"estado": "pendiente", "autorizacion": pendiente(fila)}
            if fila["vinculado_en"] is None
            else {
                "estado": "activo",
                "administrador": {
                    "id": str(fila["id"]),
                    "correo": fila["correo"],
                    "vinculado_en": instante(fila["vinculado_en"]),
                },
            }
            for fila in filas
        ]
        return paginacion(pagina, items, total)

    @router.post("/administradores/autorizaciones", status_code=201)
    def autorizar(request: Request, datos: Autorizar):
        try:
            correo = identidad.normalizar_correo(datos.correo)
        except ValueError:
            raise ErrorAdmin(422, "entrada_invalida") from None
        ahora = datetime.now(UTC)
        with Session(request.app.state.engine) as db, db.begin():
            actor = actor_reciente(request, db, ahora)
            fila = accesos.autorizar(db, actor, correo, ahora)
            if fila is None:
                raise ErrorAdmin(409, "duplicado_incompatible")
        return pendiente(fila)

    @router.delete("/administradores/autorizaciones/{id}", status_code=204)
    def cancelar(
        request: Request,
        id: UUID,
        _confirmar: Annotated[Literal["true"], Header(alias="X-Confirmar")],
    ):
        ahora = datetime.now(UTC)
        with Session(request.app.state.engine) as db, db.begin():
            actor = actor_reciente(request, db, ahora)
            if not accesos.cancelar(db, actor, id, ahora):
                raise ErrorAdmin(404, "no_disponible")

    @router.post("/administradores/{id}/revocacion", status_code=204)
    def revocar(request: Request, id: UUID, datos: Revocar):
        ahora = datetime.now(UTC)
        with Session(request.app.state.engine) as db, db.begin():
            actor = actor_reciente(request, db, ahora)
            error = accesos.revocar(db, actor, id, ahora, datos.motivo)
            if error:
                raise ErrorAdmin(409 if error == "ultimo_administrador" else 404, error)

    @router.get("/historial")
    def historial(
        request: Request,
        pagina: Pagina = 1,
        accion: Annotated[str | None, Query(min_length=1, max_length=80)] = None,
        recurso_id: Annotated[str | None, Query(pattern=r"^[a-zA-Z0-9_-]{1,80}$")] = None,
        actor_id: UUID | None = None,
        desde: datetime | None = None,
        hasta: datetime | None = None,
    ):
        if any(f is not None and f.utcoffset() is None for f in (desde, hasta)) or (
            desde is not None and hasta is not None and desde > hasta
        ):
            raise ErrorAdmin(422, "entrada_invalida")
        ahora = datetime.now(UTC)
        with Session(request.app.state.engine) as db, db.begin():
            secreto, _ = sesion_actual(request, db, ahora)
            filas, total = accesos.historial(db, pagina, accion, recurso_id, actor_id, desde, hasta)
            sesiones.actualizar_sesion(db, secreto, ahora)
        items = [
            {
                **{k: v for k, v in fila.items() if k not in {"ocurrido_en", "total"}},
                "ocurrido_en": instante(fila["ocurrido_en"]),
            }
            for fila in filas
        ]
        return paginacion(pagina, items, total)

    return router

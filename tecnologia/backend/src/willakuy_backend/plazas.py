from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from willakuy_backend.db import PlazaRegistro
from willakuy_backend.schemas import Catalogos, ListadoPlazas, Plaza


def hoy_lima() -> date:
    return datetime.now(ZoneInfo("America/Lima")).date()


def representacion(registro: PlazaRegistro, hoy: date) -> Plaza:
    datos = {nombre: getattr(registro, nombre) for nombre in Plaza.model_fields}
    if registro.estado == "VIGENTE" and registro.fecha_cierre < hoy:
        datos["estado"] = "VENCIDA"
    return Plaza.model_validate(datos)


def catalogos(session: Session) -> Catalogos:
    ugels = session.scalars(
        select(PlazaRegistro.ugel)
        .where(PlazaRegistro.publica.is_(True))
        .distinct()
        .order_by(PlazaRegistro.ugel)
    ).all()
    return Catalogos(ugels=list(ugels))


def listar(session: Session, hoy: date, ugel: str | None, pagina: int) -> ListadoPlazas:
    condiciones = [
        PlazaRegistro.publica.is_(True),
        PlazaRegistro.estado == "VIGENTE",
        PlazaRegistro.fecha_cierre >= hoy,
    ]
    if ugel is not None:
        condiciones.append(PlazaRegistro.ugel == ugel)
    total = session.scalar(select(func.count()).select_from(PlazaRegistro).where(*condiciones))
    registros = session.scalars(
        select(PlazaRegistro)
        .where(*condiciones)
        .order_by(PlazaRegistro.fecha_publicacion.desc(), PlazaRegistro.id)
        .offset((pagina - 1) * 20)
        .limit(20)
    )
    return ListadoPlazas(
        total=total, pagina=pagina, plazas=[representacion(p, hoy) for p in registros]
    )


def detalle(session: Session, hoy: date, identificador: str) -> Plaza | None:
    registro = session.scalar(
        select(PlazaRegistro).where(
            PlazaRegistro.id == identificador, PlazaRegistro.publica.is_(True)
        )
    )
    return representacion(registro, hoy) if registro is not None else None

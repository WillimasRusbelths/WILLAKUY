from datetime import datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.orm import Session

from .accesos import auditar
from .identidad import IdentidadGoogle

PLAZO_DESAFIO = timedelta(minutes=5)
PLAZO_INACTIVIDAD = timedelta(minutes=30)
PLAZO_SESION = timedelta(hours=8)
PLAZO_REAUTENTICACION = timedelta(minutes=5)


def huella(secreto: str) -> bytes:
    return sha256(secreto.encode()).digest()


def csrf(secreto: str) -> str:
    return sha256(b"csrf:" + secreto.encode()).hexdigest()


def nonce(secreto: str) -> str:
    return sha256(b"nonce:" + secreto.encode()).hexdigest()


def crear_desafio(db: Session, ahora: datetime) -> tuple[UUID, str, datetime]:
    identificador = uuid4()
    secreto = token_urlsafe(32)
    vence = ahora + PLAZO_DESAFIO
    db.execute(text("DELETE FROM admin_desafio WHERE vence_en <= :ahora"), {"ahora": ahora})
    db.execute(
        text("INSERT INTO admin_desafio VALUES (:id, :secreto, :vence)"),
        {"id": identificador, "secreto": huella(secreto), "vence": vence},
    )
    return identificador, secreto, vence


def consumir_desafio(db: Session, identificador: UUID, secreto: str, ahora: datetime) -> bool:
    return (
        db.execute(
            text("""
                DELETE FROM admin_desafio
                WHERE id = :id AND secreto_hash = :hash AND vence_en > :ahora
                RETURNING id
            """),
            {"id": identificador, "hash": huella(secreto), "ahora": ahora},
        ).scalar_one_or_none()
        is not None
    )


def bloquear_accesos(db: Session) -> None:
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended('willakuy_admin_accesos', 0))"))


def bootstrap(db: Session, correo: str, ahora: datetime) -> UUID | None:
    bloquear_accesos(db)
    if db.execute(text("SELECT 1 FROM admin_acceso LIMIT 1")).scalar_one_or_none():
        return None
    identificador = uuid4()
    db.execute(
        text("""
            INSERT INTO admin_acceso (id, correo, autorizado_en)
            VALUES (:id, :correo, :ahora)
        """),
        {"id": identificador, "correo": correo, "ahora": ahora},
    )
    auditar(db, UUID(int=0), "admin_bootstrap", identificador, ahora)
    return identificador


def vincular(db: Session, identidad: IdentidadGoogle, ahora: datetime):
    bloquear_accesos(db)
    asociado = (
        db.execute(
            text("""
            SELECT id, correo, revocado_en FROM admin_acceso
            WHERE google_sub = :sub
            FOR UPDATE
        """),
            {"sub": identidad.sub},
        )
        .mappings()
        .one_or_none()
    )
    if asociado is not None:
        return asociado if asociado["revocado_en"] is None else None
    vinculado = (
        db.execute(
            text("""
            UPDATE admin_acceso SET google_sub = :sub, vinculado_en = :ahora
            WHERE correo = :correo AND google_sub IS NULL AND revocado_en IS NULL
            RETURNING id, correo
        """),
            {"sub": identidad.sub, "correo": identidad.correo, "ahora": ahora},
        )
        .mappings()
        .one_or_none()
    )
    if vinculado is not None:
        auditar(db, vinculado["id"], "admin_vinculado", vinculado["id"], ahora)
    return vinculado


def crear_sesion(db: Session, identificador: UUID, ahora: datetime) -> str:
    secreto = token_urlsafe(32)
    db.execute(
        text("DELETE FROM admin_sesion WHERE actividad_en <= :limite"),
        {"limite": ahora - PLAZO_INACTIVIDAD},
    )
    db.execute(
        text("""
            INSERT INTO admin_sesion
                (secreto_hash, acceso_id, creada_en, actividad_en, reautenticada_en)
            VALUES (:secreto, :acceso, :ahora, :ahora, :ahora)
        """),
        {"secreto": huella(secreto), "acceso": identificador, "ahora": ahora},
    )
    return secreto


def obtener_sesion(db: Session, secreto: str, ahora: datetime):
    return (
        db.execute(
            text("""
            SELECT a.id, a.correo, a.google_sub, s.creada_en,
                   s.actividad_en, s.reautenticada_en
            FROM admin_acceso a JOIN admin_sesion s ON s.acceso_id = a.id
            WHERE s.secreto_hash = :secreto AND a.revocado_en IS NULL
              AND s.creada_en > :creada AND s.actividad_en > :actividad
            FOR UPDATE OF a
        """),
            {
                "secreto": huella(secreto),
                "creada": ahora - PLAZO_SESION,
                "actividad": ahora - PLAZO_INACTIVIDAD,
            },
        )
        .mappings()
        .one_or_none()
    )


def actualizar_sesion(db: Session, secreto: str, ahora: datetime) -> None:
    db.execute(
        text("""
            UPDATE admin_sesion SET actividad_en = GREATEST(actividad_en, :ahora)
            WHERE secreto_hash = :secreto
        """),
        {"secreto": huella(secreto), "ahora": ahora},
    )


def eliminar_sesion(db: Session, secreto: str) -> None:
    db.execute(
        text("DELETE FROM admin_sesion WHERE secreto_hash = :secreto"),
        {"secreto": huella(secreto)},
    )

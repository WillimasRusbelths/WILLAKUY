from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.orm import Session

TAMANO = 20
ACTIVO = "google_sub IS NOT NULL AND revocado_en IS NULL"


def auditar(
    db: Session,
    actor: UUID,
    accion: str,
    recurso: UUID | str,
    ahora: datetime,
    motivo: str | None = None,
) -> None:
    db.execute(
        text("""
            INSERT INTO admin_historial
                (id, actor_id, accion, recurso_id, ocurrido_en, resultado, motivo)
            VALUES (:id, :actor, :accion, :recurso, :ahora, 'confirmado', :motivo)
        """),
        {
            "id": uuid4(),
            "actor": actor,
            "accion": accion,
            "recurso": str(recurso),
            "ahora": ahora,
            "motivo": motivo,
        },
    )


def autorizar(db: Session, actor: UUID, correo: str, ahora: datetime):
    registro = (
        db.execute(
            text("""
            INSERT INTO admin_acceso (id, correo, autorizado_en)
            VALUES (:id, :correo, :ahora)
            ON CONFLICT (correo) DO NOTHING
            RETURNING id, correo, autorizado_en
        """),
            {"id": uuid4(), "correo": correo, "ahora": ahora},
        )
        .mappings()
        .one_or_none()
    )
    if registro is not None:
        auditar(db, actor, "admin_autorizado", registro["id"], ahora)
    return registro


def cancelar(db: Session, actor: UUID, recurso: UUID, ahora: datetime) -> bool:
    cancelado = db.execute(
        text("""
            DELETE FROM admin_acceso
            WHERE id = :recurso AND google_sub IS NULL AND revocado_en IS NULL
            RETURNING id
        """),
        {"recurso": recurso},
    ).scalar_one_or_none()
    if cancelado is not None:
        auditar(db, actor, "admin_autorizacion_cancelada", recurso, ahora)
    return cancelado is not None


def revocar(db: Session, actor: UUID, recurso: UUID, ahora: datetime, motivo: str) -> str | None:
    if not db.execute(
        text(f"SELECT 1 FROM admin_acceso WHERE id = :recurso AND {ACTIVO}"),
        {"recurso": recurso},
    ).scalar_one_or_none():
        return "no_disponible"
    if db.execute(text(f"SELECT count(*) FROM admin_acceso WHERE {ACTIVO}")).scalar_one() <= 1:
        return "ultimo_administrador"
    db.execute(
        text("UPDATE admin_acceso SET revocado_en = :ahora WHERE id = :recurso"),
        {"ahora": ahora, "recurso": recurso},
    )
    db.execute(text("DELETE FROM admin_sesion WHERE acceso_id = :id"), {"id": recurso})
    auditar(db, actor, "admin_revocado", recurso, ahora, motivo)
    return None


def listar(db: Session, pagina: int):
    return paginar(
        db,
        """
        SELECT id, correo, autorizado_en, vinculado_en FROM admin_acceso
        WHERE revocado_en IS NULL
        """,
        "vinculado_en DESC NULLS LAST, autorizado_en DESC, id",
        pagina,
        {},
    )


def historial(
    db: Session,
    pagina: int,
    accion: str | None,
    recurso_id: str | None,
    actor_id: UUID | None,
    desde: datetime | None,
    hasta: datetime | None,
):
    return paginar(
        db,
        """
        SELECT id, actor_id, accion, recurso_id, ocurrido_en, resultado, motivo
        FROM admin_historial
        WHERE (CAST(:accion AS text) IS NULL OR accion = :accion)
          AND (CAST(:recurso AS text) IS NULL OR recurso_id = :recurso)
          AND (CAST(:actor AS uuid) IS NULL OR actor_id = :actor)
          AND (CAST(:desde AS timestamptz) IS NULL OR ocurrido_en >= :desde)
          AND (CAST(:hasta AS timestamptz) IS NULL OR ocurrido_en <= :hasta)
        """,
        "ocurrido_en DESC, id",
        pagina,
        {
            "accion": accion,
            "recurso": recurso_id,
            "actor": actor_id,
            "desde": desde,
            "hasta": hasta,
        },
    )


def paginar(db: Session, consulta: str, orden: str, pagina: int, filtros: dict):
    filas = (
        db.execute(
            text(f"""
            WITH coincidencias AS ({consulta}),
            pagina AS (
                SELECT * FROM coincidencias ORDER BY {orden}
                LIMIT :tamano OFFSET :offset
            )
            SELECT (SELECT count(*) FROM coincidencias) AS total, pagina.*
            FROM (SELECT 1) base LEFT JOIN pagina ON true
            ORDER BY {orden}
        """),
            filtros | {"tamano": TAMANO, "offset": (pagina - 1) * TAMANO},
        )
        .mappings()
        .all()
    )
    return [fila for fila in filas if fila["id"] is not None], filas[0]["total"]

"""Credenciales de instalación y seguimientos idempotentes del catálogo.

La credencial es un valor opaco y aleatorio. El servidor guarda solo su SHA-256,
así que una copia de la base no permite suplantar instalaciones. Ningún valor de
la credencial se registra en logs ni viaja en URLs.
"""

import hashlib
import re
import secrets
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.orm import Session

from willakuy_backend.catalogo_publicaciones import _CAMPOS, _VISIBLE

COOKIE = "willakuy_instalacion"
_FORMATO = re.compile(r"[A-Za-z0-9_-]{43}")

_LISTAR = text(f"""
WITH visibles AS ({_VISIBLE})
SELECT s.alcance, s.creado_en, v.*
FROM seguimiento AS s
JOIN visibles AS v ON v.id = s.publicacion_id
WHERE s.instalacion_id = :instalacion AND s.corpus = :corpus
ORDER BY s.creado_en DESC, v.id, s.alcance
""")
_VISIBLE_POR_ID = text(f"WITH visibles AS ({_VISIBLE}) SELECT * FROM visibles WHERE id = :id")


def _hash(credencial: str) -> bytes:
    return hashlib.sha256(credencial.encode("ascii")).digest()


def registrar_instalacion(session: Session) -> str:
    """Crea una instalación y devuelve su credencial, que no vuelve a mostrarse."""
    credencial = secrets.token_urlsafe(32)
    session.execute(
        text("INSERT INTO instalacion (id, credencial_hash) VALUES (:id, :hash)"),
        {"id": uuid4(), "hash": _hash(credencial)},
    )
    session.commit()
    return credencial


def autenticar(session: Session, credencial: str | None) -> UUID | None:
    if credencial is None or not _FORMATO.fullmatch(credencial):
        return None
    return session.scalar(
        text("SELECT id FROM instalacion WHERE credencial_hash = :hash"),
        {"hash": _hash(credencial)},
    )


def listar(session: Session, corpus: str, instalacion: UUID) -> dict:
    filas = session.execute(_LISTAR, {"corpus": corpus, "instalacion": instalacion}).mappings()
    return {"items": [_seguimiento(fila) for fila in filas]}


def seguir(
    session: Session, corpus: str, instalacion: UUID, publicacion_id: str, alcance: str
) -> tuple[dict, bool] | None:
    """Alta idempotente. Devuelve el seguimiento y si se creó en esta llamada.

    Solo se puede seguir una ficha visible. La respuesta es la misma para una
    ficha inexistente o privada, como en el catálogo.
    """
    publicacion = (
        session.execute(_VISIBLE_POR_ID, {"corpus": corpus, "id": publicacion_id})
        .mappings()
        .one_or_none()
    )
    if publicacion is None:
        return None
    parametros = {
        "instalacion": instalacion,
        "corpus": corpus,
        "publicacion": publicacion_id,
        "alcance": alcance,
    }
    creado = session.scalar(
        text("""
        INSERT INTO seguimiento (instalacion_id, corpus, publicacion_id, alcance)
        VALUES (:instalacion, :corpus, :publicacion, :alcance)
        ON CONFLICT DO NOTHING
        RETURNING creado_en
        """),
        parametros,
    )
    nuevo = creado is not None
    if not nuevo:
        creado = session.scalar(
            text("""
            SELECT creado_en FROM seguimiento
            WHERE (instalacion_id, corpus, publicacion_id, alcance)
                = (:instalacion, :corpus, :publicacion, :alcance)
            """),
            parametros,
        )
    session.commit()
    return _seguimiento({**publicacion, "alcance": alcance, "creado_en": creado}), nuevo


def dejar_de_seguir(
    session: Session, corpus: str, instalacion: UUID, publicacion_id: str, alcance: str
) -> None:
    """Baja idempotente: retirar un seguimiento inexistente también termina bien."""
    session.execute(
        text("""
        DELETE FROM seguimiento
        WHERE (instalacion_id, corpus, publicacion_id, alcance)
            = (:instalacion, :corpus, :publicacion, :alcance)
        """),
        {
            "instalacion": instalacion,
            "corpus": corpus,
            "publicacion": publicacion_id,
            "alcance": alcance,
        },
    )
    session.commit()


def _seguimiento(fila) -> dict:
    return {
        "alcance": fila["alcance"],
        "creado_en": fila["creado_en"],
        "publicacion": {campo: fila[campo] for campo in _CAMPOS},
    }

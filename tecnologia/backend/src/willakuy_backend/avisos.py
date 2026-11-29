"""Historial de avisos por instalación.

Los eventos y avisos se registran en PostgreSQL al publicar (migración 0006).
Este módulo solo lee el historial propio de una instalación y marca lecturas.
"""

from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from willakuy_backend.catalogo_publicaciones import _CAMPOS, _VISIBLE

TAMANO = 20
# Solo se muestran avisos cuya ficha sigue visible; el enlace abre su versión actual.
_PROPIOS = f"""
WITH visibles AS ({_VISIBLE}), propios AS (
    SELECT a.evento_id, a.leido_en, e.motivo, e.version AS version_aviso, e.relacionada_con,
           e.creado_en, v.*
    FROM aviso AS a
    JOIN aviso_evento AS e ON e.id = a.evento_id
    JOIN visibles AS v ON v.id = e.publicacion_id
    WHERE a.instalacion_id = :instalacion AND e.corpus = :corpus
)
"""
_LISTAR = text(f"""
{_PROPIOS}, pagina AS (
    SELECT * FROM propios ORDER BY evento_id DESC LIMIT :tamano OFFSET :desplazamiento
)
SELECT pagina.*, totales.total, totales.pendientes
FROM (
    SELECT count(*) AS total, count(*) FILTER (WHERE leido_en IS NULL) AS pendientes
    FROM propios
) AS totales
LEFT JOIN pagina ON true
ORDER BY pagina.evento_id DESC
""")
_UNO = text(f"{_PROPIOS} SELECT * FROM propios WHERE evento_id = :aviso")


def listar(session: Session, corpus: str, instalacion: UUID, pagina: int = 1) -> dict:
    if not 1 <= pagina <= 2147483647:
        raise ValueError("Página de avisos fuera de rango.")
    filas = (
        session.execute(
            _LISTAR,
            {
                "corpus": corpus,
                "instalacion": instalacion,
                "tamano": TAMANO,
                "desplazamiento": (pagina - 1) * TAMANO,
            },
        )
        .mappings()
        .all()
    )
    return {
        "items": [_aviso(fila) for fila in filas if fila["evento_id"] is not None],
        "pagina": pagina,
        "tamano": TAMANO,
        "total": filas[0]["total"],
        "pendientes": filas[0]["pendientes"],
    }


def marcar_leido(session: Session, corpus: str, instalacion: UUID, aviso: int) -> dict | None:
    """Lectura idempotente: conserva la fecha de la primera lectura."""
    parametros = {"corpus": corpus, "instalacion": instalacion, "aviso": aviso}
    if session.execute(_UNO, parametros).first() is None:
        return None  # Ajeno, inexistente o con ficha no visible: misma respuesta.
    session.execute(
        text("""
        UPDATE aviso SET leido_en = now()
        WHERE evento_id = :aviso AND instalacion_id = :instalacion AND leido_en IS NULL
        """),
        parametros,
    )
    session.commit()
    return _aviso(session.execute(_UNO, parametros).mappings().one())


def _aviso(fila) -> dict:
    return {
        "id": fila["evento_id"],
        "motivo": fila["motivo"],
        "creado_en": fila["creado_en"],
        "leido_en": fila["leido_en"],
        "version": fila["version_aviso"],
        "relacionada_con": fila["relacionada_con"],
        "publicacion": {campo: fila[campo] for campo in _CAMPOS},
    }

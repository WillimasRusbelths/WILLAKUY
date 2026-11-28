"""Operaciones SQL del catálogo, independientes de OCR y generación."""

from datetime import date

from sqlalchemy import text
from sqlalchemy.orm import Session

TAMANO = 20
_VISIBLE = """
SELECT c.id, v.titulo, c.tipo, c.fecha_publicacion, c.ugel, v.fuente_url, v.version,
       c.documento_id, v.numero_normalizado
FROM catalogo_publicacion AS c
JOIN documento_sql_version AS v USING (corpus, documento_id)
WHERE c.corpus = :corpus AND c.publica AND v.activo
  AND EXISTS (
      SELECT 1 FROM documento_sql_pagina AS p
      WHERE (p.corpus, p.documento_id, p.version) = (v.corpus, v.documento_id, v.version)
        AND p.revisada
  )
"""
_CAMPOS = ("id", "titulo", "tipo", "fecha_publicacion", "ugel", "fuente_url", "version")
_CONSULTA = """
SELECT websearch_to_tsquery('spanish', coalesce(:q, '')) AS palabras,
       regexp_replace(
           regexp_replace(lower(btrim(coalesce(:q, ''))), '^n[[:space:]]*[.°º]+[[:space:]]*', ''),
           '[^a-z0-9]', '', 'g'
       ) AS numero
"""
_LISTAR = text(f"""
WITH visibles AS ({_VISIBLE}), consulta AS ({_CONSULTA}), filtradas AS (
    SELECT v.* FROM visibles AS v CROSS JOIN consulta AS t
    WHERE (CAST(:tipo AS text) IS NULL OR v.tipo = :tipo)
      AND (CAST(:anio AS integer) IS NULL OR extract(year FROM v.fecha_publicacion) = :anio)
      AND (CAST(:ugel AS text) IS NULL OR v.ugel = :ugel)
      AND (
          CAST(:q AS text) IS NULL
          OR v.numero_normalizado = t.numero
          OR to_tsvector('spanish', v.titulo) @@ t.palabras
          OR EXISTS (
              SELECT 1 FROM documento_sql_pagina AS p
              WHERE (p.corpus, p.documento_id, p.version) = (:corpus, v.documento_id, v.version)
                AND p.revisada AND p.lexemas @@ t.palabras
          )
      )
), pagina AS (
    SELECT * FROM filtradas ORDER BY fecha_publicacion DESC, id LIMIT :tamano OFFSET :desplazamiento
)
SELECT pagina.*, totales.total
FROM (SELECT count(*) AS total FROM filtradas) AS totales LEFT JOIN pagina ON true
ORDER BY pagina.fecha_publicacion DESC, pagina.id
""")
_OPCIONES = text(f"""
WITH visibles AS ({_VISIBLE})
SELECT
    ARRAY(SELECT DISTINCT tipo FROM visibles ORDER BY tipo) AS tipos,
    ARRAY(SELECT DISTINCT extract(year FROM fecha_publicacion)::int AS anio
          FROM visibles ORDER BY anio DESC) AS anios,
    ARRAY(SELECT DISTINCT ugel FROM visibles WHERE ugel IS NOT NULL ORDER BY ugel) AS ugels
""")
_FICHA = """
WITH visibles AS ({visibles}), ficha AS (
    SELECT v.* FROM visibles AS v WHERE {seleccion}
)
SELECT f.*, true AS principal FROM ficha AS f
UNION ALL
SELECT v.*, false AS principal
FROM ficha AS f
JOIN catalogo_relacion AS r ON r.corpus = :corpus AND f.id IN (r.publicacion_a, r.publicacion_b)
JOIN visibles AS v ON v.id = CASE
    WHEN f.id = r.publicacion_a THEN r.publicacion_b ELSE r.publicacion_a END
ORDER BY principal DESC, fecha_publicacion DESC, id
"""
_DETALLE = text(_FICHA.format(visibles=_VISIBLE, seleccion="v.id = :publicacion_id"))
_DESDE_DOCUMENTO = text(
    _FICHA.format(
        visibles=_VISIBLE,
        seleccion="""
        v.documento_id = :documento_id
        AND EXISTS (
            SELECT 1 FROM documento_sql_pagina AS h
            WHERE (h.corpus, h.documento_id, h.version) = (:corpus, v.documento_id, :version)
              AND h.revisada
        )
        """,
    )
)


def listar(
    session: Session,
    corpus: str,
    *,
    q: str | None = None,
    tipo: str | None = None,
    anio: int | None = None,
    ugel: str | None = None,
    pagina: int = 1,
) -> dict:
    if not 1 <= pagina <= 2147483647:
        raise ValueError("Página de catálogo fuera de rango.")
    filas = (
        session.execute(
            _LISTAR,
            {
                "corpus": corpus,
                "q": q,
                "tipo": tipo,
                "anio": anio,
                "ugel": ugel,
                "tamano": TAMANO,
                "desplazamiento": (pagina - 1) * TAMANO,
            },
        )
        .mappings()
        .all()
    )
    return {
        "items": [_resumen(fila) for fila in filas if fila["id"] is not None],
        "pagina": pagina,
        "tamano": TAMANO,
        "total": filas[0]["total"],
    }


def opciones(session: Session, corpus: str) -> dict:
    return dict(session.execute(_OPCIONES, {"corpus": corpus}).mappings().one())


def detalle(session: Session, corpus: str, publicacion_id: str) -> dict | None:
    return _ficha(session, _DETALLE, {"corpus": corpus, "publicacion_id": publicacion_id})


def desde_documento(session: Session, corpus: str, documento_id: str, version: str) -> dict | None:
    return _ficha(
        session,
        _DESDE_DOCUMENTO,
        {"corpus": corpus, "documento_id": documento_id, "version": version},
    )


def _ficha(session, consulta, parametros):
    filas = session.execute(consulta, parametros).mappings().all()
    if not filas:
        return None
    principal, *relacionadas = filas
    return {**_resumen(principal), "relacionadas": [_resumen(fila) for fila in relacionadas]}


def _resumen(fila):
    return {campo: fila[campo] for campo in _CAMPOS}


def registrar_publicacion(
    session: Session,
    corpus: str,
    publicacion_id: str,
    documento_id: str,
    *,
    tipo: str,
    fecha_publicacion: date,
    ugel: str | None = None,
    publica: bool = False,
) -> None:
    """Registra metadatos moderados. La transacción pertenece a la operación del equipo."""
    resultado = session.execute(
        text("""
        INSERT INTO catalogo_publicacion (corpus, id, documento_id, tipo, fecha_publicacion, ugel,
                                         publica)
        VALUES (:corpus, :id, :documento_id, :tipo, :fecha_publicacion, :ugel, :publica)
        ON CONFLICT (corpus, id) DO UPDATE SET tipo = EXCLUDED.tipo,
            fecha_publicacion = EXCLUDED.fecha_publicacion, ugel = EXCLUDED.ugel,
            publica = EXCLUDED.publica
        WHERE catalogo_publicacion.documento_id = EXCLUDED.documento_id
        """),
        {
            "corpus": corpus,
            "id": publicacion_id,
            "documento_id": documento_id,
            "tipo": tipo,
            "fecha_publicacion": fecha_publicacion,
            "ugel": ugel,
            "publica": publica,
        },
    )
    if resultado.rowcount != 1:
        raise ValueError("La ficha ya está asociada a otro documento.")


def vincular(session: Session, corpus: str, primera: str, segunda: str) -> None:
    """Vincula publicaciones confirmadas en el mismo corpus, en ambas direcciones."""
    if primera == segunda:
        raise ValueError("Se requieren dos publicaciones distintas.")
    a, b = sorted((primera, segunda))
    session.execute(
        text("""
        INSERT INTO catalogo_relacion (corpus, publicacion_a, publicacion_b)
        VALUES (:corpus, :a, :b) ON CONFLICT DO NOTHING
        """),
        {"corpus": corpus, "a": a, "b": b},
    )

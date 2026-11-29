"""Eventos de publicación verificada y avisos por instalación.

Los eventos se registran con triggers, en la misma transacción que publica la
versión (``RecuperadorSql.publicar``) o vincula dos fichas
(``catalogo_publicaciones.vincular``). Así ninguna ruta de publicación puede
olvidar el aviso, y un fallo revierte la publicación y sus avisos juntos.
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0006_avisos_publicacion"
down_revision = "0005_seguimiento_instalacion"
branch_labels = None
depends_on = None

# Una ficha es visible si es pública y tiene una versión activa con alguna página revisada,
# igual que en catalogo_publicaciones._VISIBLE.
_FUNCIONES = r"""
CREATE FUNCTION aviso_version_visible(p_corpus text, p_publicacion text) RETURNS text
LANGUAGE sql STABLE AS $$
    SELECT v.version
    FROM catalogo_publicacion AS c
    JOIN documento_sql_version AS v USING (corpus, documento_id)
    WHERE c.corpus = p_corpus AND c.id = p_publicacion AND c.publica AND v.activo
      AND EXISTS (
          SELECT 1 FROM documento_sql_pagina AS p
          WHERE (p.corpus, p.documento_id, p.version) = (v.corpus, v.documento_id, v.version)
            AND p.revisada
      )
$$;

-- Nueva versión activa: avisa a quien sigue la ficha (cualquier alcance) y a quien sigue
-- como convocatoria una ficha relacionada. Un destinatario recibe un solo aviso por evento.
CREATE FUNCTION aviso_por_version() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    v_publicacion text;
    v_evento bigint;
BEGIN
    SELECT c.id INTO v_publicacion FROM catalogo_publicacion AS c
    WHERE c.corpus = NEW.corpus AND c.documento_id = NEW.documento_id;
    IF v_publicacion IS NULL
       OR aviso_version_visible(NEW.corpus, v_publicacion) IS DISTINCT FROM NEW.version THEN
        RETURN NULL;
    END IF;
    INSERT INTO aviso_evento (corpus, clave, motivo, publicacion_id, version)
    VALUES (NEW.corpus, 'version:' || v_publicacion || ':' || NEW.version, 'nueva_version',
            v_publicacion, NEW.version)
    ON CONFLICT (corpus, clave) DO NOTHING
    RETURNING id INTO v_evento;
    IF v_evento IS NULL THEN
        RETURN NULL;  -- Evento ya registrado: reintento o reactivación de una versión.
    END IF;
    INSERT INTO aviso (evento_id, instalacion_id)
    SELECT DISTINCT v_evento, s.instalacion_id
    FROM seguimiento AS s
    WHERE s.corpus = NEW.corpus
      AND (
          s.publicacion_id = v_publicacion
          OR (
              s.alcance = 'convocatoria'
              AND s.publicacion_id IN (
                  SELECT CASE WHEN r.publicacion_a = v_publicacion
                              THEN r.publicacion_b ELSE r.publicacion_a END
                  FROM catalogo_relacion AS r
                  WHERE r.corpus = NEW.corpus
                    AND v_publicacion IN (r.publicacion_a, r.publicacion_b)
              )
          )
      )
    ON CONFLICT DO NOTHING;
    RETURN NULL;
END;
$$;

-- Relación visible: avisa a quien sigue cada lado como convocatoria sobre la otra ficha.
-- Si un lado aún no es visible no se registra nada; se reintenta al hacerlo público.
CREATE FUNCTION aviso_registrar_relacion(p_corpus text, p_a text, p_b text) RETURNS void
LANGUAGE plpgsql AS $$
DECLARE
    v_origen text;
    v_destino text;
    v_version text;
    v_evento bigint;
BEGIN
    FOR v_origen, v_destino IN VALUES (p_a, p_b), (p_b, p_a)
    LOOP
        v_version := aviso_version_visible(p_corpus, v_destino);
        CONTINUE WHEN v_version IS NULL OR aviso_version_visible(p_corpus, v_origen) IS NULL;
        v_evento := NULL;
        INSERT INTO aviso_evento
            (corpus, clave, motivo, publicacion_id, version, relacionada_con)
        VALUES (p_corpus, 'relacion:' || v_origen || ':' || v_destino,
                'publicacion_relacionada', v_destino, v_version, v_origen)
        ON CONFLICT (corpus, clave) DO NOTHING
        RETURNING id INTO v_evento;
        CONTINUE WHEN v_evento IS NULL;
        INSERT INTO aviso (evento_id, instalacion_id)
        SELECT DISTINCT v_evento, s.instalacion_id
        FROM seguimiento AS s
        WHERE s.corpus = p_corpus AND s.publicacion_id = v_origen
          AND s.alcance = 'convocatoria'
        ON CONFLICT DO NOTHING;
    END LOOP;
END;
$$;

CREATE FUNCTION aviso_por_relacion() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM aviso_registrar_relacion(NEW.corpus, NEW.publicacion_a, NEW.publicacion_b);
    RETURN NULL;
END;
$$;

-- Ficha que pasa a pública: registra las relaciones confirmadas mientras era privada.
CREATE FUNCTION aviso_por_ficha_publicada() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    v_relacion record;
BEGIN
    FOR v_relacion IN
        SELECT r.publicacion_a, r.publicacion_b FROM catalogo_relacion AS r
        WHERE r.corpus = NEW.corpus AND NEW.id IN (r.publicacion_a, r.publicacion_b)
        ORDER BY r.publicacion_a, r.publicacion_b
    LOOP
        PERFORM aviso_registrar_relacion(
            NEW.corpus, v_relacion.publicacion_a, v_relacion.publicacion_b
        );
    END LOOP;
    RETURN NULL;
END;
$$;

CREATE TRIGGER tr_aviso_version_activada
AFTER UPDATE OF activo ON documento_sql_version
FOR EACH ROW WHEN (NEW.activo AND NOT OLD.activo)
EXECUTE FUNCTION aviso_por_version();

CREATE TRIGGER tr_aviso_version_insertada
AFTER INSERT ON documento_sql_version
FOR EACH ROW WHEN (NEW.activo)
EXECUTE FUNCTION aviso_por_version();

CREATE TRIGGER tr_aviso_relacion
AFTER INSERT ON catalogo_relacion
FOR EACH ROW EXECUTE FUNCTION aviso_por_relacion();

CREATE TRIGGER tr_aviso_ficha_publicada
AFTER UPDATE OF publica ON catalogo_publicacion
FOR EACH ROW WHEN (NEW.publica AND NOT OLD.publica)
EXECUTE FUNCTION aviso_por_ficha_publicada();
"""


def upgrade():
    op.create_table(
        "aviso_evento",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("corpus", sa.String(80), nullable=False),
        # Clave estable del hecho publicado; repetir la publicación no crea otro evento.
        sa.Column("clave", sa.String(300), nullable=False),
        sa.Column("motivo", sa.String(30), nullable=False),
        sa.Column("publicacion_id", sa.String(80), nullable=False),
        sa.Column("version", sa.String(64), nullable=False),
        sa.Column("relacionada_con", sa.String(80)),
        sa.Column(
            "creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint("corpus", "clave", name="uq_aviso_evento_clave"),
        sa.ForeignKeyConstraint(
            ["corpus", "publicacion_id"],
            ["catalogo_publicacion.corpus", "catalogo_publicacion.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["corpus", "relacionada_con"],
            ["catalogo_publicacion.corpus", "catalogo_publicacion.id"],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "motivo IN ('nueva_version', 'publicacion_relacionada')", name="ck_aviso_evento_motivo"
        ),
        sa.CheckConstraint(
            "(motivo = 'publicacion_relacionada') = (relacionada_con IS NOT NULL)",
            name="ck_aviso_evento_relacion",
        ),
    )
    op.create_table(
        "aviso",
        sa.Column(
            "evento_id",
            sa.BigInteger(),
            sa.ForeignKey("aviso_evento.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "instalacion_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("instalacion.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("leido_en", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_aviso_instalacion", "aviso", ["instalacion_id", sa.text("evento_id DESC")])
    op.execute(_FUNCIONES)


def downgrade():
    op.execute("DROP TRIGGER tr_aviso_ficha_publicada ON catalogo_publicacion")
    op.execute("DROP TRIGGER tr_aviso_relacion ON catalogo_relacion")
    op.execute("DROP TRIGGER tr_aviso_version_insertada ON documento_sql_version")
    op.execute("DROP TRIGGER tr_aviso_version_activada ON documento_sql_version")
    op.execute("DROP FUNCTION aviso_por_ficha_publicada()")
    op.execute("DROP FUNCTION aviso_por_relacion()")
    op.execute("DROP FUNCTION aviso_registrar_relacion(text, text, text)")
    op.execute("DROP FUNCTION aviso_por_version()")
    op.execute("DROP FUNCTION aviso_version_visible(text, text)")
    op.drop_table("aviso")
    op.drop_table("aviso_evento")

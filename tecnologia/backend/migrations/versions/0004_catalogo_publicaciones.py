"""Metadatos y relaciones verificadas del catálogo del piloto."""

import sqlalchemy as sa
from alembic import op

revision = "0004_catalogo_publicaciones"
down_revision = "0003_documentos_sql"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "catalogo_publicacion",
        sa.Column("corpus", sa.String(80), primary_key=True),
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("documento_id", sa.String(200), nullable=False),
        sa.Column("tipo", sa.String(100), nullable=False),
        sa.Column("fecha_publicacion", sa.Date(), nullable=False),
        sa.Column("ugel", sa.String(100)),
        sa.Column("publica", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.UniqueConstraint("corpus", "documento_id", name="uq_catalogo_publicacion_documento"),
        sa.CheckConstraint("id ~ '^[a-zA-Z0-9_-]{1,80}$'", name="ck_catalogo_publicacion_id"),
        sa.CheckConstraint(
            "id NOT IN ('opciones', 'desde-documento')", name="ck_catalogo_publicacion_id_reservado"
        ),
        sa.CheckConstraint(
            "btrim(tipo) <> '' AND (ugel IS NULL OR btrim(ugel) <> '')",
            name="ck_catalogo_publicacion_etiquetas",
        ),
        sa.CheckConstraint(
            "fecha_publicacion >= DATE '1900-01-01' AND fecha_publicacion <= DATE '9999-12-31'",
            name="ck_catalogo_publicacion_fecha",
        ),
    )
    op.create_index(
        "ix_catalogo_publicacion_fecha",
        "catalogo_publicacion",
        ["corpus", "fecha_publicacion", "id"],
        postgresql_where=sa.text("publica"),
    )
    op.create_table(
        "catalogo_relacion",
        sa.Column("corpus", sa.String(80), primary_key=True),
        sa.Column("publicacion_a", sa.String(80), primary_key=True),
        sa.Column("publicacion_b", sa.String(80), primary_key=True),
        sa.ForeignKeyConstraint(
            ["corpus", "publicacion_a"],
            ["catalogo_publicacion.corpus", "catalogo_publicacion.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["corpus", "publicacion_b"],
            ["catalogo_publicacion.corpus", "catalogo_publicacion.id"],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            'publicacion_a COLLATE "C" < publicacion_b COLLATE "C"',
            name="ck_catalogo_relacion_orden",
        ),
    )
    op.create_index("ix_catalogo_relacion_b", "catalogo_relacion", ["corpus", "publicacion_b"])


def downgrade():
    op.drop_table("catalogo_relacion")
    op.drop_table("catalogo_publicacion")

"""Versiones y páginas para la recuperación documental sin embeddings."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import TSVECTOR

revision = "0003_documentos_sql"
down_revision = "0002_corpus_rag"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "documento_sql_version",
        sa.Column("corpus", sa.String(80), primary_key=True),
        sa.Column("documento_id", sa.String(200), primary_key=True),
        sa.Column("version", sa.String(64), primary_key=True),
        sa.Column("titulo", sa.Text(), nullable=False),
        sa.Column("fuente_url", sa.Text(), nullable=False),
        sa.Column("numero_normalizado", sa.Text(), nullable=True),
        sa.Column("paginas", sa.Integer(), nullable=False),
        sa.Column("estado", sa.Text(), nullable=False),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.CheckConstraint("paginas >= 1", name="ck_documento_sql_paginas"),
        sa.CheckConstraint("version ~ '^[a-f0-9]{64}$'", name="ck_documento_sql_hash"),
        sa.CheckConstraint(
            "estado IN ('pendiente_ocr', 'extraida', 'cuota_agotada', 'tiempo_agotado', "
            "'proveedor_no_disponible', 'respuesta_invalida')",
            name="ck_documento_sql_estado",
        ),
        sa.CheckConstraint("NOT activo OR estado = 'extraida'", name="ck_documento_sql_activo"),
    )
    op.create_index(
        "uq_documento_sql_activo",
        "documento_sql_version",
        ["corpus", "documento_id"],
        unique=True,
        postgresql_where=sa.text("activo"),
    )
    op.create_index(
        "ix_documento_sql_numero",
        "documento_sql_version",
        ["corpus", "numero_normalizado"],
        postgresql_where=sa.text("activo AND numero_normalizado IS NOT NULL"),
    )
    op.create_table(
        "documento_sql_pagina",
        sa.Column("corpus", sa.String(80), primary_key=True),
        sa.Column("documento_id", sa.String(200), primary_key=True),
        sa.Column("version", sa.String(64), primary_key=True),
        sa.Column("pagina", sa.Integer(), primary_key=True),
        sa.Column("texto", sa.Text(), nullable=False),
        sa.Column("requiere_revision", sa.Boolean(), nullable=False),
        sa.Column("revisada", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "lexemas",
            TSVECTOR(),
            sa.Computed("to_tsvector('spanish'::regconfig, texto)", persisted=True),
        ),
        sa.ForeignKeyConstraint(
            ["corpus", "documento_id", "version"],
            [
                "documento_sql_version.corpus",
                "documento_sql_version.documento_id",
                "documento_sql_version.version",
            ],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint("pagina >= 1", name="ck_documento_sql_pagina"),
        sa.CheckConstraint(
            "NOT revisada OR length(btrim(texto)) > 0", name="ck_documento_sql_revision"
        ),
    )
    op.create_index(
        "ix_documento_sql_lexemas",
        "documento_sql_pagina",
        ["lexemas"],
        postgresql_using="gin",
        postgresql_where=sa.text("revisada"),
    )


def downgrade():
    op.drop_table("documento_sql_pagina")
    op.drop_table("documento_sql_version")

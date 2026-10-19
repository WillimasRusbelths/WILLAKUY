"""Corpus, versiones PDF y fragmentos E5. Se integra después de 0001_plazas de Juan."""

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

revision = "0002_corpus_rag"
down_revision = "0001_plazas"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table(
        "rag_corpus",
        sa.Column("nombre", sa.String(80), primary_key=True),
        sa.Column("modelo_firma", sa.String(64), nullable=False),
        sa.Column("configuracion", sa.JSON(), nullable=False),
        sa.Column("dimension", sa.Integer(), nullable=False),
        sa.CheckConstraint("dimension = 384", name="ck_rag_dimension"),
    )
    op.create_table(
        "rag_documento",
        sa.Column("corpus", sa.String(80), primary_key=True),
        sa.Column("documento_id", sa.String(200), primary_key=True),
        sa.Column("version", sa.String(64), primary_key=True),
        sa.Column("titulo", sa.Text(), nullable=False),
        sa.Column("fuente_url", sa.Text(), nullable=False),
        sa.Column("paginas", sa.Integer(), nullable=False),
        sa.Column("activo", sa.Boolean(), nullable=False),
        sa.Column("fragmentacion", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["corpus"], ["rag_corpus.nombre"]),
        sa.CheckConstraint("paginas > 0", name="ck_rag_paginas"),
        sa.CheckConstraint("version ~ '^[a-f0-9]{64}$'", name="ck_rag_hash"),
    )
    op.create_index(
        "uq_rag_documento_activo",
        "rag_documento",
        ["corpus", "documento_id"],
        unique=True,
        postgresql_where=sa.text("activo"),
    )
    op.create_table(
        "rag_fragmento",
        sa.Column("corpus", sa.String(80), primary_key=True),
        sa.Column("documento_id", sa.String(200), primary_key=True),
        sa.Column("version", sa.String(64), primary_key=True),
        sa.Column("orden", sa.Integer(), primary_key=True),
        sa.Column("pagina", sa.Integer(), nullable=False),
        sa.Column("texto", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(384), nullable=False),
        sa.ForeignKeyConstraint(
            ["corpus", "documento_id", "version"],
            [
                "rag_documento.corpus",
                "rag_documento.documento_id",
                "rag_documento.version",
            ],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "pagina >= 1 AND orden >= 0 AND length(trim(texto)) > 0",
            name="ck_rag_fragmento",
        ),
    )


def downgrade():
    op.drop_table("rag_fragmento")
    op.drop_index("uq_rag_documento_activo", table_name="rag_documento")
    op.drop_table("rag_documento")
    op.drop_table("rag_corpus")
    # La extensión puede ser usada por otros módulos; no se elimina.

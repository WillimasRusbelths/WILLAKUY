"""Credenciales de instalación y seguimientos del catálogo del piloto."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0005_seguimiento_instalacion"
down_revision = "0004_catalogo_publicaciones"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "instalacion",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        # Solo se guarda el SHA-256 de la credencial opaca; nunca la credencial.
        sa.Column("credencial_hash", sa.LargeBinary(32), nullable=False),
        sa.Column(
            "creada_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint("credencial_hash", name="uq_instalacion_credencial"),
        sa.CheckConstraint(
            "octet_length(credencial_hash) = 32", name="ck_instalacion_credencial_hash"
        ),
    )
    op.create_table(
        "seguimiento",
        sa.Column(
            "instalacion_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("instalacion.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("corpus", sa.String(80), primary_key=True),
        sa.Column("publicacion_id", sa.String(80), primary_key=True),
        sa.Column("alcance", sa.String(20), primary_key=True),
        sa.Column(
            "creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(
            ["corpus", "publicacion_id"],
            ["catalogo_publicacion.corpus", "catalogo_publicacion.id"],
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "alcance IN ('documento', 'convocatoria')", name="ck_seguimiento_alcance"
        ),
    )
    # La tarea 3.2 busca a los seguidores de una publicación al registrar un evento.
    op.create_index(
        "ix_seguimiento_publicacion", "seguimiento", ["corpus", "publicacion_id", "alcance"]
    )


def downgrade():
    op.drop_table("seguimiento")
    op.drop_table("instalacion")

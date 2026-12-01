"""Autorización local de Google y sesiones administrativas independientes."""

import sqlalchemy as sa
from alembic import op

revision = "0007_acceso_administrativo"
down_revision = "0006_avisos_publicacion"
branch_labels = None
depends_on = None


def upgrade():
    instante = sa.DateTime(timezone=True)
    op.create_table(
        "admin_acceso",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("correo", sa.String(254), nullable=False, unique=True),
        sa.Column("google_sub", sa.String(255), unique=True),
        sa.Column("autorizado_en", instante, nullable=False),
        sa.Column("vinculado_en", instante),
        sa.Column("revocado_en", instante),
        sa.CheckConstraint(
            "(google_sub IS NULL) = (vinculado_en IS NULL)", name="ck_admin_acceso_vinculado"
        ),
    )
    op.create_table(
        "admin_desafio",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("secreto_hash", sa.LargeBinary(32), nullable=False),
        sa.Column("vence_en", instante, nullable=False),
    )
    op.create_index("ix_admin_desafio_vencimiento", "admin_desafio", ["vence_en"])
    op.create_table(
        "admin_sesion",
        sa.Column("secreto_hash", sa.LargeBinary(32), primary_key=True),
        sa.Column(
            "acceso_id",
            sa.Uuid(),
            sa.ForeignKey("admin_acceso.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("creada_en", instante, nullable=False),
        sa.Column("actividad_en", instante, nullable=False),
        sa.Column("reautenticada_en", instante, nullable=False),
    )
    op.create_index("ix_admin_sesion_acceso", "admin_sesion", ["acceso_id"])
    op.create_index("ix_admin_sesion_actividad", "admin_sesion", ["actividad_en"])
    op.create_table(
        "admin_historial",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("actor_id", sa.Uuid(), nullable=False),
        sa.Column("accion", sa.String(80), nullable=False),
        sa.Column("recurso_id", sa.String(80), nullable=False),
        sa.Column("ocurrido_en", instante, nullable=False),
        sa.Column("resultado", sa.String(80), nullable=False),
        sa.Column("motivo", sa.String(500)),
    )
    op.create_index("ix_admin_historial_fecha", "admin_historial", ["ocurrido_en", "id"])


def downgrade():
    op.drop_table("admin_historial")
    op.drop_table("admin_sesion")
    op.drop_table("admin_desafio")
    op.drop_table("admin_acceso")

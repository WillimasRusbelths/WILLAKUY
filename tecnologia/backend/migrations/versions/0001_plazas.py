"""Plazas estructuradas de S1; esquema documental pertenece a Henry."""

import sqlalchemy as sa
from alembic import op

revision = "0001_plazas"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "plaza",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("codigo", sa.String(), nullable=False),
        sa.Column("institucion", sa.String(), nullable=False),
        sa.Column("ugel", sa.String(), nullable=False),
        sa.Column("cargo", sa.String(), nullable=False),
        sa.Column("fecha_publicacion", sa.Date(), nullable=False),
        sa.Column("fecha_cierre", sa.Date(), nullable=False),
        sa.Column("estado", sa.String(), nullable=False),
        sa.Column("fuente_url", sa.String(), nullable=False),
        sa.Column("publica", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("codigo", "institucion", name="uq_plaza_identidad"),
        sa.CheckConstraint("estado IN ('VIGENTE','VENCIDA','CERRADA')", name="ck_plaza_estado"),
        sa.CheckConstraint("fecha_cierre >= fecha_publicacion", name="ck_plaza_fechas"),
    )
    op.create_index("ix_plaza_listado", "plaza", ["publica", "estado", "fecha_cierre", "ugel"])


def downgrade() -> None:
    op.drop_table("plaza")

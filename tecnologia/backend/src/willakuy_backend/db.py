from datetime import date

from sqlalchemy import Boolean, CheckConstraint, Date, Index, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class PlazaRegistro(Base):
    __tablename__ = "plaza"
    __table_args__ = (
        UniqueConstraint("codigo", "institucion", name="uq_plaza_identidad"),
        CheckConstraint("estado IN ('VIGENTE','VENCIDA','CERRADA')", name="ck_plaza_estado"),
        CheckConstraint("fecha_cierre >= fecha_publicacion", name="ck_plaza_fechas"),
        Index("ix_plaza_listado", "publica", "estado", "fecha_cierre", "ugel"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True)
    codigo: Mapped[str] = mapped_column(String, nullable=False)
    institucion: Mapped[str] = mapped_column(String, nullable=False)
    ugel: Mapped[str] = mapped_column(String, nullable=False)
    cargo: Mapped[str] = mapped_column(String, nullable=False)
    fecha_publicacion: Mapped[date] = mapped_column(Date, nullable=False)
    fecha_cierre: Mapped[date] = mapped_column(Date, nullable=False)
    estado: Mapped[str] = mapped_column(String, nullable=False)
    fuente_url: Mapped[str] = mapped_column(String, nullable=False)
    publica: Mapped[bool] = mapped_column(Boolean, nullable=False)

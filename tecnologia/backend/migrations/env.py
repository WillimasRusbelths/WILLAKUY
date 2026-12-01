from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool
from willakuy_backend.config import Settings
from willakuy_backend.db import Base

target_metadata = Base.metadata


def include_object(obj, name, type_, reflected, compare_to):
    # Estas tablas se mantienen por migraciones, fuera del ORM de plazas.
    return not (
        type_ == "table"
        and name
        in {
            "rag_corpus",
            "rag_documento",
            "rag_fragmento",
            "documento_sql_version",
            "documento_sql_pagina",
            "catalogo_publicacion",
            "catalogo_relacion",
            "instalacion",
            "seguimiento",
            "aviso_evento",
            "aviso",
            "admin_acceso",
            "admin_desafio",
            "admin_sesion",
            "admin_historial",
        }
    )


if context.is_offline_mode():
    context.configure(
        url=Settings.from_env().database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        include_object=include_object,
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(Settings.from_env().database_url, poolclass=NullPool)
    try:
        with engine.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                include_object=include_object,
            )
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()

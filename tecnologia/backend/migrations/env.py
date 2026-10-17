from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

from willakuy_backend.config import Settings
from willakuy_backend.db import Base

target_metadata = Base.metadata

if context.is_offline_mode():
    context.configure(
        url=Settings.from_env().database_url,
        target_metadata=target_metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(Settings.from_env().database_url, poolclass=NullPool)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()

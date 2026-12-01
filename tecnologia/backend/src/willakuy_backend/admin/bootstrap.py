from datetime import UTC, datetime

from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from willakuy_backend.config import Settings

from . import sesiones
from .identidad import normalizar_correo


def main() -> int:
    try:
        settings = Settings.from_env()
        correo = normalizar_correo(input("Correo Google del primer administrador: "))
    except (EOFError, RuntimeError, ValueError) as error:
        print(str(error) or "Ingrese un correo autorizado.")
        return 1
    engine = create_engine(settings.database_url, connect_args={"connect_timeout": 3})
    try:
        with Session(engine) as db, db.begin():
            registrado = sesiones.bootstrap(db, correo, datetime.now(UTC))
    except SQLAlchemyError:
        print("No se pudo registrar la autorización. Compruebe conexión y migraciones.")
        return 1
    finally:
        engine.dispose()
    if registrado is None:
        print("El acceso inicial ya fue registrado.")
        return 1
    print("Autorización inicial pendiente de vinculación con Google.")
    return 0

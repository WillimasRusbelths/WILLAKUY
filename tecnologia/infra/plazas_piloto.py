"""Siembra temporal de las plazas sintéticas del ensayo interno de S7."""

import argparse
import csv
import json
import sys
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from willakuy_backend.config import Settings
from willakuy_backend.importador import importar_csv
from willakuy_backend.plazas import hoy_lima

_FIXTURE = Path(__file__).resolve().parents[1] / "rag/tests/fixtures/plazas-sinteticas.csv"


def sembrar_plazas_piloto(session: Session, *, fecha: date | None = None) -> dict:
    referencia = fecha if fecha is not None else hoy_lima()
    with _FIXTURE.open(encoding="utf-8", newline="") as stream:
        lector = csv.DictReader(stream)
        filas = list(lector)
        campos = lector.fieldnames
    plaza = next(fila for fila in filas if fila["id"] == "demo-001")
    plaza["fecha_publicacion"] = referencia.isoformat()
    plaza["fecha_cierre"] = (referencia + timedelta(days=7)).isoformat()

    with TemporaryDirectory() as carpeta:
        copia = Path(carpeta) / _FIXTURE.name
        with copia.open("w", encoding="utf-8", newline="") as stream:
            escritor = csv.DictWriter(stream, fieldnames=campos)
            escritor.writeheader()
            escritor.writerows(filas)
        resultado = importar_csv(session, copia)
    if not any(fila.get("id") == plaza["id"] for fila in resultado["filas"]):
        raise ValueError("La importación no registró la plaza sintética del ensayo.")
    return {
        "fecha_lima": referencia.isoformat(),
        "importacion": resultado,
        "plaza_esperada": {campo: valor for campo, valor in plaza.items() if campo != "publica"},
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fecha", type=date.fromisoformat, help="Fecha ISO del ensayo en Lima.")
    args = parser.parse_args(argv)
    try:
        engine = create_engine(
            Settings.from_env().database_url, connect_args={"connect_timeout": 3}
        )
        try:
            with Session(engine) as session:
                reporte = sembrar_plazas_piloto(session, fecha=args.fecha)
        finally:
            engine.dispose()
    except (OSError, ValueError, RuntimeError, SQLAlchemyError):
        print("No se pudo sembrar la base de ensayo. Revise su configuración.", file=sys.stderr)
        return 2
    print(json.dumps(reporte, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

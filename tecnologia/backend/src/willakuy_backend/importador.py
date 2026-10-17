import argparse
import csv
import json
import sys
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy import create_engine, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from willakuy_backend.config import Settings
from willakuy_backend.db import PlazaRegistro
from willakuy_backend.schemas import Plaza


def importar_csv(session: Session, archivo: Path, simulacion: bool = False) -> dict:
    """Valida y aplica un CSV local en una transaccion; no elimina registros."""
    reporte = {
        "simulacion": simulacion,
        "aceptadas": 0,
        "existentes": 0,
        "rechazadas": 0,
        "filas": [],
    }
    vistas = set()
    ids_vistos = {}
    with archivo.open(encoding="utf-8-sig", newline="") as stream, session.begin():
        reader = csv.DictReader(stream)
        esperadas = set(Plaza.model_fields) | {"publica"}
        if (
            reader.fieldnames is None
            or set(reader.fieldnames) != esperadas
            or len(reader.fieldnames) != len(esperadas)
        ):
            raise ValueError("Cabecera CSV incompatible con la plantilla de S1")
        for numero, fila in enumerate(reader, start=2):
            try:
                if None in fila or any(v is None for v in fila.values()):
                    raise ValueError("Numero de columnas incorrecto")
                publica = fila.pop("publica")
                if publica not in {"true", "false"}:
                    raise ValueError("publica debe ser true o false")
                plaza = Plaza.model_validate(fila)
                if any(
                    not getattr(plaza, campo).strip()
                    for campo in ("codigo", "institucion", "ugel", "cargo", "id")
                ):
                    raise ValueError("Identidad, UGEL y cargo no pueden estar vacios")
                if plaza.fecha_cierre < plaza.fecha_publicacion:
                    raise ValueError("Cierre anterior a publicacion")
                identidad = (plaza.codigo, plaza.institucion)
                if plaza.id in ids_vistos and ids_vistos[plaza.id] != identidad:
                    raise ValueError("ID utilizado por otra plaza")
                existente = session.scalar(
                    select(PlazaRegistro).where(
                        PlazaRegistro.codigo == plaza.codigo,
                        PlazaRegistro.institucion == plaza.institucion,
                    )
                )
                por_id = session.get(PlazaRegistro, plaza.id)
                if por_id and (por_id.codigo, por_id.institucion) != identidad:
                    raise ValueError("ID utilizado por otra plaza")
                if existente and existente.id != plaza.id:
                    raise ValueError("La identidad existente tiene otro ID")
                if identidad in vistas:
                    reporte["existentes"] += 1
                    reporte["filas"].append({"fila": numero, "resultado": "duplicada_en_archivo"})
                    continue
                vistas.add(identidad)
                ids_vistos[plaza.id] = identidad
                datos = plaza.model_dump() | {"publica": publica == "true"}
                if existente:
                    for campo, valor in datos.items():
                        setattr(existente, campo, valor)
                    estado = "existente"
                    reporte["existentes"] += 1
                else:
                    session.add(PlazaRegistro(**datos))
                    estado = "aceptada"
                    reporte["aceptadas"] += 1
                session.flush()
                reporte["filas"].append({"fila": numero, "resultado": estado, "id": plaza.id})
            except ValidationError as exc:
                reporte["rechazadas"] += 1
                campos = sorted({str(error["loc"][0]) for error in exc.errors()})
                reporte["filas"].append(
                    {
                        "fila": numero,
                        "resultado": "rechazada",
                        "motivo": "Campos invalidos: " + ", ".join(campos),
                    }
                )
            except ValueError as exc:
                reporte["rechazadas"] += 1
                reporte["filas"].append(
                    {"fila": numero, "resultado": "rechazada", "motivo": str(exc)}
                )
        if simulacion:
            session.rollback()
    return reporte


def main() -> int:
    parser = argparse.ArgumentParser(description="Importa CSV estructurado de plazas S1")
    parser.add_argument("archivo", type=Path)
    parser.add_argument("--simulacion", action="store_true")
    args = parser.parse_args()
    engine = None
    try:
        settings = Settings.from_env()
        engine = create_engine(settings.database_url, connect_args={"connect_timeout": 3})
        with Session(engine) as session:
            reporte = importar_csv(session, args.archivo, args.simulacion)
        print(json.dumps(reporte, ensure_ascii=False))
        return 1 if reporte["rechazadas"] else 0
    except (OSError, UnicodeError, csv.Error, ValueError, RuntimeError, SQLAlchemyError):
        print(
            "No se pudo importar. Revise archivo, configuracion y DB; sin cambios parciales.",
            file=sys.stderr,
        )
        return 2
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())

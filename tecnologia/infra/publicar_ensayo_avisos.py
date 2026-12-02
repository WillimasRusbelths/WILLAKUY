"""Publica una fase del ensayo sintético de avisos en la base elegida por el operador."""

import argparse
import asyncio
import json
import os
from datetime import date
from hashlib import sha256
from io import BytesIO
from itertools import islice
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import psycopg
from pypdf import PdfReader
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from willakuy_backend.catalogo_publicaciones import registrar_publicacion
from willakuy_rag.recuperacion_sql import RecuperadorSql

FIXTURES = Path(__file__).resolve().parents[2] / "tecnologia/rag/tests/fixtures/ensayo-avisos"
DOCUMENTO = "ensayo-avisos-willakuy"
TITULO = "Ensayo sintético de avisos de WILLAKUY"
TIPO = "Ensayo sintético"
FECHA_SINTETICA = date(2026, 11, 28)


class ErrorEnsayo(ValueError):
    pass


def fuentes(origen):
    parsed = urlsplit(origen)
    if (
        not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or origen != f"{parsed.scheme}://{parsed.netloc}"
        or (
            parsed.scheme != "https"
            and (parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost"})
        )
    ):
        raise ErrorEnsayo("Indique un origen HTTPS o HTTP local sin ruta ni credenciales.")
    return {
        fase: f"{origen}/fixtures/ensayo-avisos/{fase}.pdf" for fase in ("base", "actualizacion")
    }


def preparar(fase, url):
    nombre = f"{fase}.pdf"
    huellas = json.loads((FIXTURES / "sha256.json").read_text(encoding="utf-8"))
    pdf = (FIXTURES / nombre).read_bytes()
    if sha256(pdf).hexdigest() != huellas[nombre]:
        raise ErrorEnsayo("El PDF local no coincide con el inventario.")
    with httpx.stream("GET", url, timeout=12) as respuesta:
        respuesta.raise_for_status()
        copia = b"".join(islice(respuesta.iter_bytes(8192), 32))
    if copia != pdf:
        raise ErrorEnsayo("La copia accesible desde el cliente no coincide con el PDF local.")
    lector = PdfReader(BytesIO(pdf), strict=True)
    if len(lector.pages) != 1:
        raise ErrorEnsayo("El documento de ensayo debe tener una página.")
    texto = lector.pages[0].extract_text().strip()
    if "DOCUMENTO SINTÉTICO" not in texto:
        raise ErrorEnsayo("El documento de ensayo carece de la marca de prueba.")
    return pdf, texto, huellas


def verificar_estado(conn, corpus, fase, urls, huellas):
    revision = conn.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one()
    if revision != "0006_avisos_publicacion":
        raise ErrorEnsayo("La base de ensayo debe estar en 0006_avisos_publicacion.")
    esperadas = {huellas[f"{etapa}.pdf"]: url for etapa, url in urls.items()}
    registros = conn.exec_driver_sql(
        """SELECT version, fuente_url, activo, estado, titulo FROM documento_sql_version
           WHERE corpus = %s AND documento_id = %s""",
        (corpus, DOCUMENTO),
    ).mappings()
    activa = None
    for fila in registros:
        if (
            esperadas.get(fila["version"]) != fila["fuente_url"]
            or fila["titulo"] != TITULO
            or fila["estado"] != "extraida"
        ):
            raise ErrorEnsayo("El documento de ensayo tiene una versión incompatible.")
        if fila["activo"]:
            activa = fila["version"]
    ficha = conn.exec_driver_sql(
        """SELECT documento_id, tipo, fecha_publicacion, ugel, publica
           FROM catalogo_publicacion WHERE corpus = %s AND id = %s""",
        (corpus, DOCUMENTO),
    ).one_or_none()
    if ficha is not None and tuple(ficha) != (DOCUMENTO, TIPO, FECHA_SINTETICA, None, True):
        raise ErrorEnsayo("Ya existe una ficha incompatible para el ensayo.")
    if fase == "base" and activa == huellas["actualizacion.pdf"]:
        raise ErrorEnsayo("La actualización ya está activa. El ensayo no vuelve a la versión base.")
    if fase == "actualizacion":
        if activa is None:
            raise ErrorEnsayo("Primero publique la versión base y sígala desde la app.")
        if activa == huellas["base.pdf"]:
            seguidor = conn.exec_driver_sql(
                """SELECT 1 FROM seguimiento
                   WHERE corpus = %s AND publicacion_id = %s LIMIT 1""",
                (corpus, DOCUMENTO),
            ).scalar_one_or_none()
            if not seguidor:
                raise ErrorEnsayo(
                    "Active un seguimiento de prueba antes de publicar la actualización."
                )


async def publicar(database_url, corpus, fase, origen):
    motor = RecuperadorSql(database_url, corpus)
    urls = fuentes(origen)
    pdf, texto, huellas = preparar(fase, urls[fase])

    async def extraer(_pdf):
        return [{"pagina": 1, "texto": texto, "requiere_revision": False}]

    url = database_url.replace("postgres://", "postgresql://", 1)
    engine = create_engine(url.replace("postgresql://", "postgresql+psycopg://", 1))
    try:
        with engine.begin() as control:
            # Serializa ambos comandos de ensayo; la activación usa el lock del motor.
            control.exec_driver_sql(
                "SELECT pg_advisory_xact_lock(hashtext(%s), hashtext(%s))",
                ("willakuy_ensayo_publicar", corpus),
            )
            verificar_estado(control, corpus, fase, urls, huellas)
            resultado = await motor.incorporar(
                pdf,
                documento_id=DOCUMENTO,
                titulo=TITULO,
                fuente_url=urls[fase],
                extraer_paginas=extraer,
            )
            if resultado["estado"] != "extraida":
                raise ErrorEnsayo("La página sintética no pudo incorporarse.")
            with Session(engine) as sesion, sesion.begin():
                registrar_publicacion(
                    sesion,
                    corpus,
                    DOCUMENTO,
                    DOCUMENTO,
                    tipo=TIPO,
                    fecha_publicacion=FECHA_SINTETICA,
                    publica=True,
                )
            await motor.publicar(DOCUMENTO, resultado["version"], [1])
            return resultado
    finally:
        engine.dispose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fase", choices=("base", "actualizacion"))
    parser.add_argument("--corpus", required=True)
    parser.add_argument("--origen-fixtures", required=True)
    args = parser.parse_args()
    url = os.environ.get("DATABASE_URL")
    if not url:
        parser.exit(1, "Configure DATABASE_URL en el entorno privado del operador.\n")
    try:
        resultado = asyncio.run(publicar(url, args.corpus, args.fase, args.origen_fixtures))
    except ErrorEnsayo as error:
        parser.exit(1, f"{error}\n")
    except (ValueError, OSError, SQLAlchemyError, psycopg.Error, httpx.HTTPError) as error:
        parser.exit(1, f"Ensayo interrumpido ({type(error).__name__}).\n")
    print(json.dumps({"corpus": args.corpus, "fase": args.fase, **resultado}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

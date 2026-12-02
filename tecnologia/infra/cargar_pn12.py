"""Carga explícita del corpus sintético PN12 para el piloto desplegado."""

import argparse
import asyncio
import hashlib
import json
import os
import sys
from datetime import date
from pathlib import Path

import httpx
import psycopg
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from willakuy_backend import catalogo_publicaciones
from willakuy_rag.recuperacion_sql import RecuperadorSql

ROOT = Path(__file__).resolve().parents[2]
PDFS = ROOT / "tecnologia/rag/tests/fixtures/piloto-nube-12"
OCR = ROOT / "tecnologia/rag/tests/evaluation/piloto_nube_12/ocr_henry/extraccion.json"
FUENTES = "https://willakuy-web.onrender.com/fixtures/piloto-nube-12"
ESPERADOS = {"pn12-cronograma", "pn12-resolucion", "pn12-plazas", "pn12-fe-erratas"}


def preparar():
    inventario = json.loads((PDFS / "inventario.json").read_text(encoding="utf-8"))
    extraccion = json.loads(OCR.read_text(encoding="utf-8"))
    documentos = inventario["documentos"]
    if not inventario["sintetico"] or {d["documento_id"] for d in documentos} != ESPERADOS:
        raise ValueError("El inventario no corresponde a los cuatro documentos PN12.")
    ocr = {doc["documento_id"]: doc for doc in extraccion["documentos"]}
    if set(ocr) != ESPERADOS or len(extraccion["documentos"]) != 4:
        raise ValueError("La extracción no corresponde al inventario.")
    preparados = []
    with httpx.Client(timeout=30, follow_redirects=False) as cliente:
        for doc in documentos:
            registro = ocr[doc["documento_id"]]
            pdf = (PDFS / doc["archivo"]).read_bytes()
            version = hashlib.sha256(pdf).hexdigest()
            if (
                version != doc["sha256"]
                or version != registro["version"]
                or doc["archivo"] != registro["archivo"]
                or doc["fuente_url"] != registro["fuente_url"]
            ):
                raise ValueError("El PDF o su procedencia no coincide con la extracción.")
            url = f"{FUENTES}/{doc['archivo']}"
            respuesta = cliente.get(url)
            respuesta.raise_for_status()
            if hashlib.sha256(respuesta.content).hexdigest() != version:
                raise ValueError("La fuente pública no coincide con el PDF del inventario.")
            paginas = registro["paginas"]
            if [p["pagina"] for p in paginas] != list(range(1, doc["paginas"] + 1)):
                raise ValueError("Las páginas OCR están incompletas.")
            if not all(p["requiere_revision"] is True and p["texto"].strip() for p in paginas):
                raise ValueError("El OCR no corresponde al lote pendiente de revisión.")
            preparados.append((doc, pdf, url, paginas))
    return preparados


async def cargar(database_url, corpus, preparados):
    recuperador = RecuperadorSql(database_url, corpus)
    url = database_url.replace("postgres://", "postgresql+psycopg://", 1)
    engine = create_engine(url.replace("postgresql://", "postgresql+psycopg://", 1))
    resultados = []
    try:
        with engine.connect() as conn:
            revision = conn.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one()
            if revision != "0006_avisos_publicacion":
                raise ValueError("La migración de la base no es 0006_avisos_publicacion.")
        for doc, pdf, url, paginas in preparados:
            doc_id, version = doc["documento_id"], doc["sha256"]
            with engine.connect() as conn:
                existente = conn.exec_driver_sql(
                    "SELECT titulo, fuente_url, activo, estado FROM documento_sql_version "
                    "WHERE corpus=%s AND documento_id=%s AND version=%s",
                    (corpus, doc_id, version),
                ).fetchone()
                otras = conn.exec_driver_sql(
                    "SELECT count(*) FROM documento_sql_version "
                    "WHERE corpus=%s AND documento_id=%s AND version<>%s AND activo",
                    (corpus, doc_id, version),
                ).scalar_one()
                if otras:
                    raise ValueError(f"{doc_id} ya tiene otra versión activa.")
                ficha = conn.exec_driver_sql(
                    "SELECT documento_id, tipo, fecha_publicacion, ugel, publica "
                    "FROM catalogo_publicacion WHERE corpus=%s AND id=%s",
                    (corpus, doc_id),
                ).fetchone()
                fecha = date(2027, 1, 2 if doc_id == "pn12-fe-erratas" else 1)
                if ficha and tuple(ficha) != (doc_id, doc["tipo"], fecha, None, True):
                    raise ValueError(f"La ficha existente de {doc_id} requiere revisión.")
                if existente:
                    filas = conn.exec_driver_sql(
                        "SELECT pagina, texto, requiere_revision FROM documento_sql_pagina "
                        "WHERE corpus=%s AND documento_id=%s AND version=%s ORDER BY pagina",
                        (corpus, doc_id, version),
                    ).fetchall()
                    esperadas = [(p["pagina"], p["texto"], p["requiere_revision"]) for p in paginas]
                    if (
                        existente.titulo != doc["titulo"]
                        or existente.fuente_url != url
                        or existente.estado != "extraida"
                        or filas != esperadas
                    ):
                        raise ValueError(f"Los datos existentes de {doc_id} requieren revisión.")

            async def ocr_revisable(archivo, *, original=pdf, paginas_ocr=paginas):
                if archivo != original:
                    raise ValueError("El PDF no coincide con la extracción.")
                return [
                    {k: p[k] for k in ("pagina", "texto", "requiere_revision")} for p in paginas_ocr
                ]

            resultado = await recuperador.incorporar(
                pdf,
                documento_id=doc_id,
                titulo=doc["titulo"],
                fuente_url=url,
                numero=doc["titulo"].split()[-1],
                extraer_paginas=ocr_revisable,
            )
            if resultado["estado"] != "extraida":
                raise ValueError(f"La extracción de {doc_id} está en {resultado['estado']}.")
            await recuperador.publicar(doc_id, version, [p["pagina"] for p in paginas])
            with Session(engine) as sesion, sesion.begin():
                catalogo_publicaciones.registrar_publicacion(
                    sesion,
                    corpus,
                    doc_id,
                    doc_id,
                    tipo=doc["tipo"],
                    fecha_publicacion=fecha,
                    publica=True,
                )
            resultados.append(
                {
                    "documento_id": doc_id,
                    "version": version,
                    "paginas": len(paginas),
                    "reutilizada": resultado["reutilizada"],
                }
            )
        with Session(engine) as sesion, sesion.begin():
            catalogo_publicaciones.vincular(sesion, corpus, "pn12-cronograma", "pn12-fe-erratas")
        return resultados
    finally:
        engine.dispose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", required=True, help="Valor exacto de RAG_CORPUS en la API.")
    args = parser.parse_args()
    try:
        url = os.environ["DATABASE_URL"]
        preparados = preparar()
        resultado = asyncio.run(cargar(url, args.corpus, preparados))
    except (
        KeyError,
        ValueError,
        OSError,
        psycopg.Error,
        SQLAlchemyError,
        httpx.HTTPError,
    ) as error:
        print(f"Carga interrumpida ({type(error).__name__}).", file=sys.stderr)
        return 1
    print(
        json.dumps({"corpus": args.corpus, "documentos": resultado}, ensure_ascii=False, indent=2)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

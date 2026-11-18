"""Contraste de los casos sintéticos de S5 en una base temporal con E5 real."""

import argparse
import asyncio
import json
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

from willakuy_rag.config import Settings
from willakuy_rag.embeddings import E5Encoder, ModelManifest
from willakuy_rag.ingestion.inventario import cargar_inventario
from willakuy_rag.retrieval import Retriever

from tecnologia.infra.testing import ROOT, temporary_databases

FIXTURES = Path(__file__).parent / "fixtures" / "corpus-s5"
PRINCIPAL = "s5-principal"
AUXILIAR = "s5-auxiliar"


def cargar_casos():
    inventarios = {}
    documentos = {}
    for nombre in ("base", "auxiliar", "revision"):
        path = FIXTURES / f"inventario-{nombre}.json"
        inventarios[nombre] = path
        filas = json.loads(path.read_text(encoding="utf-8"))["documentos"]
        for fila, doc in zip(filas, cargar_inventario(path), strict=True):
            documentos[fila["archivo"]] = doc
    casos = json.loads((FIXTURES / "casos.json").read_text(encoding="utf-8"))
    return casos, inventarios, documentos


def ingerir(inventario, corpus, entorno):
    proceso = subprocess.run(
        [sys.executable, "-m", "willakuy_rag.cli", "ingerir-inventario", str(inventario)],
        cwd=ROOT,
        env=entorno | {"RAG_CORPUS": corpus, "PYTHONIOENCODING": "utf-8"},
        capture_output=True,
        encoding="utf-8",
        check=True,
    )
    return {"corpus": corpus, "inventario": inventario.name, **json.loads(proceso.stdout)}


def contrastar(caso, documentos, fragmentos):
    esperado = caso["esperado"]
    doc = documentos[esperado["archivo"]]
    excluidos = {
        (documentos[nombre].document_id, documentos[nombre].version)
        for nombre in caso["excluir_archivos"]
    }
    top = []
    posicion = None
    campos = ("documento_id", "version", "pagina", "fuente_url")
    for indice, fragmento in enumerate(fragmentos, 1):
        clave = (fragmento["documento_id"], fragmento["version"])
        top.append({campo: fragmento[campo] for campo in campos} | {"excluido": clave in excluidos})
        if (
            posicion is None
            and clave == (doc.document_id, doc.version)
            and fragmento["pagina"] == esperado["pagina"]
            and fragmento["fuente_url"] == doc.source_url
            and esperado["pasaje"] in fragmento["texto"]
        ):
            posicion = indice
    return {
        "caso": caso["id"],
        "corpus": caso["corpus"],
        "fase": caso["fase"],
        "posicion_esperada": posicion,
        "aprobado": posicion is not None and not any(fila["excluido"] for fila in top),
        "top5": top,
    }


def evaluar(manifiesto):
    datos, inventarios, documentos = cargar_casos()
    manifest = ModelManifest(manifiesto)
    encoder = E5Encoder(manifest)
    resultados = []
    with temporary_databases("rag") as urls:
        database = urls["rag"]
        config = Settings(database, manifiesto)
        entorno = os.environ | {
            "DATABASE_URL": database,
            "RAG_MODEL_MANIFEST": str(manifiesto),
            "RAG_CHUNK_TOKENS": str(config.chunk_tokens),
            "RAG_OVERLAP_TOKENS": str(config.overlap_tokens),
            "RAG_CPU_THREADS": str(config.cpu_threads),
        }
        migracion = ["alembic", "-c", "tecnologia/backend/alembic.ini", "upgrade", "head"]
        subprocess.run([sys.executable, "-m", *migracion], cwd=ROOT, env=entorno, check=True)
        retrievers = {
            corpus: Retriever(replace(config, corpus=corpus), encoder=encoder)
            for corpus in (PRINCIPAL, AUXILIAR)
        }
        ingestas = [ingerir(inventarios["auxiliar"], AUXILIAR, entorno)]
        for fase in ("base", "revision"):
            ingestas.append(ingerir(inventarios[fase], PRINCIPAL, entorno))
            for caso in datos["casos"]:
                if caso["fase"] == fase:
                    resultados.append(
                        contrastar(
                            caso,
                            documentos,
                            asyncio.run(
                                retrievers[caso["corpus"]].buscar(caso["consulta"], datos["limite"])
                            ),
                        )
                    )
    return {
        "modelo": manifest.data["model_id"],
        "revision": manifest.data["revision"],
        "ingestas": ingestas,
        "casos": resultados,
        "apto": len(resultados) == len(datos["casos"]) > 0
        and all(caso["aprobado"] for caso in resultados),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modelo", required=True, type=Path, help="Manifiesto E5 verificado.")
    parser.add_argument("--salida", required=True, type=Path, help="Reporte JSON nuevo.")
    args = parser.parse_args(argv)
    if args.salida.exists():
        parser.error("La ruta de salida ya existe. Indique un archivo nuevo.")
    try:
        reporte = evaluar(args.modelo.resolve())
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        with args.salida.open("x", encoding="utf-8") as salida:
            json.dump(reporte, salida, indent=2, ensure_ascii=False)
            salida.write("\n")
    except Exception as exc:
        print(f"No se completó el contraste de S5 ({type(exc).__name__}).", file=sys.stderr)
        return 2
    return 0 if reporte["apto"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

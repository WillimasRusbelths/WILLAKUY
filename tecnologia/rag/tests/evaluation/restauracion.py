"""Contrasta la recuperación RAG de S6 en dos bases de prueba ya preparadas."""

import argparse
import asyncio
import json
import os
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

from psycopg.conninfo import conninfo_to_dict
from willakuy_rag.config import Settings
from willakuy_rag.embeddings import E5Encoder, ModelManifest
from willakuy_rag.retrieval import Retriever

from tecnologia.rag.tests.evaluar_corpus_s5 import cargar_casos, contrastar

PROCEDENCIA = ("documento_id", "version", "pagina", "fuente_url")


def _citas(filas):
    return Counter(tuple(fila[campo] for campo in PROCEDENCIA) for fila in filas)


def comparar_caso(caso, documentos, origen, restaurada):
    anterior = contrastar(caso, documentos, origen)
    posterior = contrastar(caso, documentos, restaurada)
    esperado = caso["esperado"]
    doc = documentos[esperado["archivo"]]
    coincide = _citas(anterior["top5"]) == _citas(posterior["top5"])
    return {
        "caso": caso["id"],
        "corpus": caso["corpus"],
        "esperado": {
            "documento_id": doc.document_id,
            "version": doc.version,
            "pagina": esperado["pagina"],
            "fuente_url": doc.source_url,
        },
        "exclusiones": [
            {"documento_id": documentos[nombre].document_id, "version": documentos[nombre].version}
            for nombre in caso["excluir_archivos"]
        ],
        "origen": anterior,
        "restaurada": posterior,
        "misma_procedencia": coincide,
        "aprobado": anterior["aprobado"] and posterior["aprobado"] and coincide,
    }


def _destino_postgres(config):
    datos = conninfo_to_dict(config.database_url)
    return (
        datos.get("hostaddr") or datos.get("host"),
        datos.get("port", "5432"),
        datos.get("dbname"),
    )


async def evaluar_restauracion(origen_url: str, restaurada_url: str, manifiesto: Path) -> dict:
    """Busca en el origen y en la restauración que prepara I1, con un único E5."""
    origen = Settings(origen_url, manifiesto)
    restaurada = Settings(restaurada_url, manifiesto)
    if _destino_postgres(origen) == _destino_postgres(restaurada):
        raise ValueError("Se requieren dos bases de prueba distintas.")

    datos, _, documentos = cargar_casos()
    # La copia se toma con la revisión de la hemeroteca ya activa.
    casos = [caso for caso in datos["casos"] if caso["fase"] == "revision"]
    manifest = ModelManifest(manifiesto)
    encoder = E5Encoder(manifest)
    recuperadores = {
        corpus: (
            Retriever(replace(origen, corpus=corpus), encoder=encoder),
            Retriever(replace(restaurada, corpus=corpus), encoder=encoder),
        )
        for corpus in dict.fromkeys(caso["corpus"] for caso in casos)
    }
    resultados = []
    for caso in casos:
        antes, despues = recuperadores[caso["corpus"]]
        consulta, limite = caso["consulta"], datos["limite"]
        resultados.append(
            comparar_caso(
                caso,
                documentos,
                await antes.buscar(consulta, limite),
                await despues.buscar(consulta, limite),
            )
        )
    return {
        "modelo": manifest.data["model_id"],
        "revision": manifest.data["revision"],
        "casos": resultados,
        "apto": bool(resultados) and all(caso["aprobado"] for caso in resultados),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modelo", required=True, type=Path, help="Manifiesto E5 verificado.")
    parser.add_argument(
        "--salida", required=True, type=Path, help="Ruta nueva para el reporte JSON."
    )
    args = parser.parse_args(argv)
    if args.salida.exists():
        parser.error("La ruta de salida ya existe. Indique un archivo nuevo.")
    try:
        reporte = asyncio.run(
            evaluar_restauracion(
                os.environ["WILLAKUY_TEST_ORIGIN_URL"],
                os.environ["WILLAKUY_TEST_RESTORED_URL"],
                args.modelo.resolve(),
            )
        )
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        with args.salida.open("x", encoding="utf-8") as archivo:
            json.dump(reporte, archivo, ensure_ascii=False, indent=2)
            archivo.write("\n")
    except Exception as exc:
        print(f"No se completó el contraste de S6 ({type(exc).__name__}).", file=sys.stderr)
        return 2
    return 0 if reporte["apto"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

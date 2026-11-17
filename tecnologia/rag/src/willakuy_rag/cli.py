import argparse
import asyncio
import json
from dataclasses import asdict
from pathlib import Path

from willakuy_rag.embeddings import download_model
from willakuy_rag.ingestion import extract_pdf
from willakuy_rag.ingestion.inventario import cargar_inventario
from willakuy_rag.retrieval import crear_retriever
from willakuy_rag.utils import PdfIngestionError, RagUnavailableError


def _ingerir_inventario(path: Path) -> int:
    documentos = cargar_inventario(path)
    procesados = []
    try:
        retriever = crear_retriever()
        for doc in documentos:
            procesados.append(retriever.ingest_document(doc))
    except (RagUnavailableError, ValueError) as exc:
        servicio_no_disponible = isinstance(exc, RagUnavailableError)
        print(
            json.dumps(
                {
                    "codigo": (
                        "SERVICIO_NO_DISPONIBLE" if servicio_no_disponible else "ENTRADA_INVALIDA"
                    ),
                    "procesados": procesados,
                    "pendientes": [
                        {"documento_id": doc.document_id, "version": doc.version}
                        for doc in documentos[len(procesados) :]
                    ],
                },
                ensure_ascii=False,
            )
        )
        return 3 if servicio_no_disponible else 2
    print(json.dumps({"procesados": procesados, "pendientes": []}, ensure_ascii=False))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Ingesta local y recuperación documental WILLAKUY."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    model = commands.add_parser(
        "descargar-modelo", help="Descarga explícita y manifiesto SHA verificable."
    )
    model.add_argument("--destino", type=Path, required=True)
    model.add_argument(
        "--revision",
        help="SHA de Hugging Face; por defecto usa la revisión versionada en model.json.",
    )
    for name in ["extraer", "ingerir"]:
        command = commands.add_parser(name)
        command.add_argument("archivo", type=Path)
        command.add_argument("--documento-id", required=True)
        command.add_argument("--titulo", required=True)
        command.add_argument("--fuente-url", required=True)
    validate = commands.add_parser("validar-inventario", help="Verifica el lote local sin indexar.")
    validate.add_argument("inventario", type=Path)
    batch = commands.add_parser("ingerir-inventario", help="Indexa un lote local ya validado.")
    batch.add_argument("inventario", type=Path)
    search = commands.add_parser("buscar")
    search.add_argument("consulta")
    search.add_argument("--limite", type=int, default=5)
    args = parser.parse_args(argv)
    try:
        if args.command == "descargar-modelo":
            result = {"manifiesto": str(download_model(args.destino, args.revision))}
        elif args.command in {"extraer", "ingerir"}:
            metadata = dict(
                document_id=args.documento_id, title=args.titulo, source_url=args.fuente_url
            )
            if args.command == "extraer":
                result = asdict(extract_pdf(args.archivo, **metadata))
            else:
                result = crear_retriever().ingest(args.archivo, **metadata)
        elif args.command == "validar-inventario":
            result = {
                "documentos": [
                    {
                        "documento_id": doc.document_id,
                        "version": doc.version,
                        "paginas": len(doc.pages),
                    }
                    for doc in cargar_inventario(args.inventario)
                ]
            }
        elif args.command == "ingerir-inventario":
            return _ingerir_inventario(args.inventario)
        else:
            result = {
                "consulta": args.consulta,
                "resultados": asyncio.run(crear_retriever().buscar(args.consulta, args.limite)),
            }
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except PdfIngestionError as exc:
        print(json.dumps({"codigo": "ENTRADA_INVALIDA", "mensaje": str(exc)}, ensure_ascii=False))
        return 2
    except ValueError:
        print(
            json.dumps(
                {"codigo": "ENTRADA_INVALIDA", "mensaje": "Revise PDF, metadatos y parámetros."}
            )
        )
        return 2
    except RagUnavailableError:
        print(
            json.dumps(
                {
                    "codigo": "SERVICIO_NO_DISPONIBLE",
                    "mensaje": "No se pudo acceder al modelo o índice documental verificado.",
                }
            )
        )
        return 3


if __name__ == "__main__":
    raise SystemExit(main())

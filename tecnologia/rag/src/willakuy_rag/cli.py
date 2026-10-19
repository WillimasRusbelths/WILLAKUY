import argparse
import asyncio
import json
from dataclasses import asdict
from pathlib import Path

from willakuy_rag.embeddings import download_model
from willakuy_rag.ingestion import extract_pdf
from willakuy_rag.retrieval import crear_retriever
from willakuy_rag.utils import PdfIngestionError, RagUnavailableError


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

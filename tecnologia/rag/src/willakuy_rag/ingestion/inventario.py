"""Validación local del inventario documental v1 antes de la ingesta."""

import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from willakuy_rag.ingestion import Document, extract_pdf
from willakuy_rag.utils import PdfIngestionError

_CAMPOS = {"archivo", "documento_id", "titulo", "fuente_url", "sha256", "tipo"}


def _objeto_sin_duplicados(pares):
    objeto = dict(pares)
    if len(objeto) != len(pares):
        raise ValueError("Clave JSON repetida.")
    return objeto


def _texto(valor):
    return (
        isinstance(valor, str)
        and bool(valor.strip())
        and valor == valor.strip()
        and valor.isprintable()
    )


def _documento(base: Path, fila: object) -> Document:
    if not isinstance(fila, dict) or not _CAMPOS <= fila.keys() <= _CAMPOS | {"autorizacion"}:
        raise PdfIngestionError("Campos de inventario inválidos.")
    if not all(_texto(fila[campo]) for campo in _CAMPOS):
        raise PdfIngestionError("Los campos requeridos deben contener texto sin espacios externos.")
    if fila["tipo"] not in {"sintetico", "institucional"}:
        raise PdfIngestionError("El tipo debe ser sintetico o institucional.")
    if "autorizacion" in fila or fila["tipo"] == "institucional":
        if not _texto(fila.get("autorizacion")):
            raise PdfIngestionError("Se requiere una referencia de autorización válida.")
    if not re.fullmatch(r"[a-f0-9]{64}", fila["sha256"]):
        raise PdfIngestionError("El SHA-256 debe tener 64 caracteres hexadecimales en minúsculas.")
    fuente = fila["fuente_url"]
    try:
        urlsplit(fuente).port
        if any(c.isspace() or ord(c) < 32 or c == "\\" for c in fuente):
            raise ValueError
    except ValueError:
        raise PdfIngestionError("Fuente HTTP(S) inválida.") from None
    doc = extract_pdf(
        base / fila["archivo"],
        document_id=fila["documento_id"],
        title=fila["titulo"],
        source_url=fuente,
    )
    if doc.version != fila["sha256"]:
        raise PdfIngestionError("El SHA-256 no coincide con el PDF local.")
    return doc


def cargar_inventario(path: Path) -> tuple[Document, ...]:
    """Verifica metadatos y PDFs en orden; filas con el mismo ID pueden ser revisiones."""
    try:
        data = json.loads(
            path.read_text(encoding="utf-8"), object_pairs_hook=_objeto_sin_duplicados
        )
    except (OSError, ValueError):
        raise PdfIngestionError("No se pudo leer un inventario JSON válido.") from None
    if (
        not isinstance(data, dict)
        or data.keys() != {"version", "documentos"}
        or type(data["version"]) is not int
        or data["version"] != 1
        or not isinstance(data["documentos"], list)
        or not data["documentos"]
    ):
        raise PdfIngestionError(
            "Se requiere el inventario v1 con una lista de documentos no vacía."
        )
    documentos = []
    vistos = set()
    for numero, fila in enumerate(data["documentos"], 1):
        try:
            doc = _documento(path.parent, fila)
            identidad = (doc.document_id, doc.version)
            if identidad in vistos:
                raise PdfIngestionError("El par de ID y versión está duplicado.")
        except PdfIngestionError as exc:
            raise PdfIngestionError(f"Fila {numero}: {exc}") from None
        vistos.add(identidad)
        documentos.append(doc)
    return tuple(documentos)

import hashlib
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit

from pypdf import PdfReader

from willakuy_rag.utils import PdfIngestionError


@dataclass(frozen=True)
class Page:
    number: int
    text: str


@dataclass(frozen=True)
class Document:
    document_id: str
    title: str
    source_url: str
    version: str
    pages: tuple[Page, ...]


def extract_pdf(path: Path, *, document_id: str, title: str, source_url: str) -> Document:
    try:
        source = urlsplit(source_url)
        valid_source = (
            source.scheme in {"http", "https"}
            and source.hostname
            and source.username is None
            and source.password is None
        )
    except ValueError:
        valid_source = False
    if not document_id.strip() or len(document_id) > 200 or not title.strip() or not valid_source:
        raise PdfIngestionError("Se requiere identidad, título y fuente HTTP(S) sin credenciales.")
    try:
        content = Path(path).read_bytes()
        reader = PdfReader(BytesIO(content), strict=True)
        if reader.is_encrypted:
            raise PdfIngestionError("No se admiten PDFs cifrados.")
        pages = tuple(Page(i, page.extract_text() or "") for i, page in enumerate(reader.pages, 1))
        if not pages or not any(page.text.strip() for page in pages):
            raise PdfIngestionError("PDF sin texto extraíble; esta entrega no realiza OCR.")
    except PdfIngestionError:
        raise
    except Exception:
        raise PdfIngestionError("No se pudo leer un PDF válido con texto extraíble.") from None
    return Document(
        document_id.strip(), title.strip(), source_url, hashlib.sha256(content).hexdigest(), pages
    )

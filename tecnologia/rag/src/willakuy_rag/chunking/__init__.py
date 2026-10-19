from dataclasses import dataclass
from typing import Protocol

from willakuy_rag.ingestion import Document


class Tokenizer(Protocol):
    def __call__(self, text: str, **kwargs) -> dict: ...


@dataclass(frozen=True)
class Chunk:
    page: int
    ordinal: int
    text: str


def split_pages(document: Document, tokenizer: Tokenizer, *, tokens=256, overlap=32) -> list[Chunk]:
    if not 16 <= tokens <= 480 or not 0 <= overlap < tokens:
        raise ValueError("Tamaño o solapamiento inválido.")
    chunks = []
    for page in document.pages:
        if not page.text.strip():
            continue
        offsets = tokenizer(
            page.text, add_special_tokens=False, return_offsets_mapping=True, truncation=False
        )["offset_mapping"]
        if not offsets:
            continue
        for start in range(0, len(offsets), tokens - overlap):
            end = min(start + tokens, len(offsets))
            # Cortar el texto original evita inventar espacios o mezclar páginas.
            text = page.text[offsets[start][0] : offsets[end - 1][1]].strip()
            if text:
                chunks.append(Chunk(page.number, len(chunks), text))
            if end == len(offsets):
                break
    if not chunks:
        raise ValueError("El tokenizador no produjo fragmentos de texto.")
    return chunks

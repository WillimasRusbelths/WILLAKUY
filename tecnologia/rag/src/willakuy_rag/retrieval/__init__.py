import asyncio
from pathlib import Path

from willakuy_rag.chunking import split_pages
from willakuy_rag.config import Settings
from willakuy_rag.embeddings import E5Encoder, ModelManifest
from willakuy_rag.ingestion import Document, extract_pdf
from willakuy_rag.utils import RagUnavailableError
from willakuy_rag.vectordb import PgVectorStore

__all__ = ["Retriever", "RagUnavailableError", "crear_retriever"]


class Retriever:
    def __init__(self, settings: Settings, *, encoder=None):
        self.settings = settings
        self.encoder = (
            encoder
            if encoder is not None
            else E5Encoder(ModelManifest(settings.model_manifest), threads=settings.cpu_threads)
        )
        self.store = PgVectorStore(
            settings.database_url, settings.corpus, self.encoder.signature, self.encoder.metadata
        )

    def ingest(self, path: Path, *, document_id: str, title: str, source_url: str) -> dict:
        document = extract_pdf(path, document_id=document_id, title=title, source_url=source_url)
        return self.ingest_document(document)

    def ingest_document(self, document: Document) -> dict:
        """Indexa el contenido ya extraído y verificado por el llamador."""
        chunking = {
            "version": 1,
            "tokens": self.settings.chunk_tokens,
            "overlap": self.settings.overlap_tokens,
            "page_boundaries": True,
        }
        result = {
            "documento_id": document.document_id,
            "version": document.version,
            "paginas": len(document.pages),
        }
        if self.store.existing(document, chunking):
            return {**result, "estado": "existente"}
        chunks = split_pages(
            document,
            self.encoder.tokenizer,
            tokens=self.settings.chunk_tokens,
            overlap=self.settings.overlap_tokens,
        )
        vectors = self.encoder.passages([chunk.text for chunk in chunks])
        inserted = self.store.insert(document, chunks, vectors, chunking)
        return {
            **result,
            "estado": "indexado" if inserted else "existente",
            "fragmentos": len(chunks),
        }

    async def preparar(self) -> None:
        """Prepara E5 sin consultar la base documental; ver `E5Encoder.preparar`."""
        try:
            await asyncio.to_thread(self.encoder.preparar)
        except RagUnavailableError:
            raise
        except Exception:
            raise RagUnavailableError("Modelo RAG no disponible.") from None

    async def buscar(self, consulta: str, limite: int = 5) -> list[dict]:
        if (
            not isinstance(consulta, str)
            or not consulta.strip()
            or len(consulta) > 500
            or type(limite) is not int
            or not 1 <= limite <= 5
        ):
            raise ValueError("Consulta no vacía de hasta 500 caracteres y límite 1..5 requeridos.")
        return await asyncio.to_thread(self._buscar, consulta, limite)

    def _buscar(self, consulta: str, limite: int) -> list[dict]:
        if not self.store.has_active_documents():
            return []
        return self.store.search(self.encoder.query(consulta), limite)

    async def comprobar_disponibilidad(self) -> None:
        """Comprueba el almacenamiento documental sin cargar ni usar el modelo E5."""
        await asyncio.to_thread(self.store.check_available)


def crear_retriever() -> Retriever:
    """Fábrica síncrona compatible con Juanjo y con la CLI de evaluación de Elio."""
    try:
        return Retriever(Settings.from_env())
    except (ValueError, RagUnavailableError):
        raise RagUnavailableError("Configuración o modelo RAG no disponible.") from None

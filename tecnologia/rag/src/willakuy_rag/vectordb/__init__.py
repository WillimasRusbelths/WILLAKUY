from contextlib import contextmanager

import numpy as np
import psycopg
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from willakuy_rag.chunking import Chunk
from willakuy_rag.ingestion import Document
from willakuy_rag.utils import RagUnavailableError


class PgVectorStore:
    def __init__(self, database_url: str, corpus: str, signature: str, metadata: dict):
        self._dsn = database_url
        self.corpus = corpus
        self.signature = signature
        self.metadata = metadata

    @contextmanager
    def connection(self):
        try:
            with psycopg.connect(self._dsn, connect_timeout=3, row_factory=dict_row) as conn:
                register_vector(conn)
                yield conn
        except psycopg.Error:
            raise RagUnavailableError(
                "Base documental no disponible; verifique servicio y migraciones."
            ) from None

    def _check_model(self, conn) -> bool:
        config = conn.execute(
            "SELECT modelo_firma, dimension FROM rag_corpus WHERE nombre=%s", (self.corpus,)
        ).fetchone()
        if config and (config["modelo_firma"] != self.signature or config["dimension"] != 384):
            raise RagUnavailableError("El modelo de consulta no coincide con el índice documental.")
        return config is not None

    @staticmethod
    def _same_document(row: dict, document: Document, chunking: dict):
        if (
            row["titulo"] != document.title
            or row["fuente_url"] != document.source_url
            or row["fragmentacion"] != chunking
            or row["paginas"] != len(document.pages)
        ):
            raise ValueError("La versión ya existe con otros metadatos o fragmentación.")

    def existing(self, document: Document, chunking: dict) -> bool:
        with self.connection() as conn:
            self._check_model(conn)
            row = conn.execute(
                "SELECT * FROM rag_documento WHERE corpus=%s AND documento_id=%s AND version=%s",
                (self.corpus, document.document_id, document.version),
            ).fetchone()
            if row:
                self._same_document(row, document, chunking)
            return row is not None

    def has_active_documents(self) -> bool:
        with self.connection() as conn:
            self._check_model(conn)
            return conn.execute(
                "SELECT EXISTS(SELECT 1 FROM rag_documento WHERE corpus=%s AND activo) AS hay",
                (self.corpus,),
            ).fetchone()["hay"]

    def check_available(self) -> None:
        """Solo lectura, sin vectores: DB, extensión, tablas y firma. Corpus vacío es válido."""
        with self.connection() as conn:
            self._check_model(conn)
            conn.execute("SELECT 1 FROM rag_documento WHERE corpus=%s LIMIT 1", (self.corpus,))
            conn.execute("SELECT 1 FROM rag_fragmento WHERE corpus=%s LIMIT 1", (self.corpus,))

    def insert(
        self, document: Document, chunks: list[Chunk], vectors: np.ndarray, chunking: dict
    ) -> bool:
        vectors = np.asarray(vectors, dtype=np.float32)
        if (
            not chunks
            or vectors.shape != (len(chunks), 384)
            or not np.isfinite(vectors).all()
            or not np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-4)
        ):
            raise RagUnavailableError("Embeddings inválidos para persistir.")
        with self.connection() as conn:
            # Serializa ingestas del mismo corpus, incluso entre procesos.
            conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (self.corpus,))
            if not self._check_model(conn):
                conn.execute(
                    "INSERT INTO rag_corpus(nombre,modelo_firma,configuracion,dimension) "
                    "VALUES(%s,%s,%s,384)",
                    (self.corpus, self.signature, Jsonb(self.metadata)),
                )
            old = conn.execute(
                "SELECT * FROM rag_documento WHERE corpus=%s AND documento_id=%s AND version=%s",
                (self.corpus, document.document_id, document.version),
            ).fetchone()
            if old:
                self._same_document(old, document, chunking)
                return False
            conn.execute(
                "UPDATE rag_documento SET activo=false "
                "WHERE corpus=%s AND documento_id=%s AND activo",
                (self.corpus, document.document_id),
            )
            conn.execute(
                "INSERT INTO rag_documento(corpus,documento_id,version,titulo,fuente_url,"
                "paginas,activo,fragmentacion) "
                "VALUES(%s,%s,%s,%s,%s,%s,true,%s)",
                (
                    self.corpus,
                    document.document_id,
                    document.version,
                    document.title,
                    document.source_url,
                    len(document.pages),
                    Jsonb(chunking),
                ),
            )
            with conn.cursor() as cursor:
                cursor.executemany(
                    "INSERT INTO rag_fragmento(corpus,documento_id,version,orden,pagina,"
                    "texto,embedding) "
                    "VALUES(%s,%s,%s,%s,%s,%s,%s)",
                    [
                        (
                            self.corpus,
                            document.document_id,
                            document.version,
                            chunk.ordinal,
                            chunk.page,
                            chunk.text,
                            vector,
                        )
                        for chunk, vector in zip(chunks, vectors, strict=True)
                    ],
                )
        return True

    def search(self, vector: np.ndarray, limit: int) -> list[dict]:
        vector = np.asarray(vector, dtype=np.float32)
        if (
            vector.shape != (384,)
            or not np.isfinite(vector).all()
            or not np.isclose(np.linalg.norm(vector), 1.0, atol=1e-4)
        ):
            raise RagUnavailableError("Embedding de consulta inválido.")
        with self.connection() as conn:
            self._check_model(conn)
            rows = conn.execute(
                "SELECT f.documento_id,d.titulo,f.version,f.pagina,f.texto,d.fuente_url, "
                "1 - (f.embedding <=> %s) AS puntuacion "
                "FROM rag_fragmento f JOIN rag_documento d "
                "USING(corpus,documento_id,version) "
                "WHERE f.corpus=%s AND d.activo "
                "ORDER BY f.embedding <=> %s, f.documento_id, f.version, f.orden LIMIT %s",
                (vector, self.corpus, vector, limit),
            ).fetchall()
        return rows

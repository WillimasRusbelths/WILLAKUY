"""DB real + encoder controlado SOLO para transacciones y contrato; no métricas RAG."""

import asyncio
from dataclasses import replace
from pathlib import Path

import numpy as np
import psycopg
import pytest
from willakuy_rag.chunking import Chunk
from willakuy_rag.config import Settings
from willakuy_rag.ingestion import extract_pdf
from willakuy_rag.retrieval import Retriever
from willakuy_rag.utils import RagUnavailableError

from .conftest import TestOnlyEncoder

pytestmark = pytest.mark.postgres


def provider(dsn, **kwargs):
    return Retriever(Settings(dsn, Path("/no-se-usa-en-test"), **kwargs), encoder=TestOnlyEncoder())


def test_reingest_no_duplicates_and_citations_match(postgres_url, pdf_path, pdf_metadata):
    rag = provider(postgres_url)
    assert rag.ingest(pdf_path, **pdf_metadata)["estado"] == "indexado"
    assert rag.ingest(pdf_path, **pdf_metadata)["estado"] == "existente"
    results = asyncio.run(rag.buscar("pregunta"))
    document = extract_pdf(pdf_path, **pdf_metadata)
    assert len(results) == 3
    for row in results:
        assert set(row) == {
            "documento_id",
            "titulo",
            "version",
            "pagina",
            "texto",
            "fuente_url",
            "puntuacion",
        }
        assert row["texto"] in document.pages[row["pagina"] - 1].text
        assert row["documento_id"] == document.document_id
        assert row["version"] == document.version and row["fuente_url"] == document.source_url
        assert np.isfinite(row["puntuacion"])
    with psycopg.connect(postgres_url) as conn:
        assert conn.execute("SELECT count(*) FROM rag_documento").fetchone()[0] == 1
        assert conn.execute("SELECT count(*) FROM rag_fragmento").fetchone()[0] == 3


def test_empty_corpus_does_not_invent_results_or_call_model(postgres_url):
    rag = provider(postgres_url)

    def fail(text):
        raise AssertionError("No se necesita un vector en un corpus vacío")

    rag.encoder.query = fail
    assert asyncio.run(rag.buscar("pregunta")) == []


def test_limit_five_and_corpus_isolation(postgres_url, pdf_path, pdf_metadata):
    rag = provider(postgres_url)
    for i in range(3):
        rag.ingest(pdf_path, **{**pdf_metadata, "document_id": f"sintetico-{i}"})
    assert len(asyncio.run(rag.buscar("pregunta"))) == 5
    assert len(asyncio.run(rag.buscar("pregunta", 1))) == 1
    assert asyncio.run(provider(postgres_url, corpus="otro").buscar("pregunta")) == []


def test_model_mismatch_prevents_ingest_and_query(postgres_url, pdf_path, pdf_metadata):
    rag = provider(postgres_url)
    rag.ingest(pdf_path, **pdf_metadata)
    incompatible = provider(postgres_url)
    incompatible.store.signature = "b" * 64
    with pytest.raises(RagUnavailableError):
        asyncio.run(incompatible.buscar("consulta"))
    with pytest.raises(RagUnavailableError):
        incompatible.ingest(pdf_path, **pdf_metadata)


def test_same_hash_requires_same_provenance_and_chunking(postgres_url, pdf_path, pdf_metadata):
    rag = provider(postgres_url)
    rag.ingest(pdf_path, **pdf_metadata)
    with pytest.raises(ValueError):
        rag.ingest(pdf_path, **{**pdf_metadata, "source_url": "https://example.org/otra"})
    with pytest.raises(ValueError):
        provider(postgres_url, chunk_tokens=128).ingest(pdf_path, **pdf_metadata)


def test_embedding_failure_leaves_database_unchanged(postgres_url, pdf_path, pdf_metadata):
    rag = provider(postgres_url)
    rag.encoder.passages = lambda texts: np.ones((len(texts), 768))
    with pytest.raises(RagUnavailableError):
        rag.ingest(pdf_path, **pdf_metadata)
    with psycopg.connect(postgres_url) as conn:
        assert conn.execute("SELECT count(*) FROM rag_documento").fetchone()[0] == 0
        assert conn.execute("SELECT count(*) FROM rag_corpus").fetchone()[0] == 0


def test_version_switch_is_atomic_and_historical_version_stays_inactive(
    postgres_url, pdf_path, pdf_metadata
):
    rag = provider(postgres_url)
    rag.ingest(pdf_path, **pdf_metadata)
    original = extract_pdf(pdf_path, **pdf_metadata)
    updated = replace(original, version="f" * 64)
    chunking = {"version": 1, "tokens": 256, "overlap": 32, "page_boundaries": True}
    # Segunda inserción viola la PK y debe revertir también la desactivación anterior.
    chunks = [Chunk(1, 0, "nuevo"), Chunk(1, 0, "duplicado")]
    with pytest.raises(RagUnavailableError):
        rag.store.insert(updated, chunks, rag.encoder.passages(["nuevo", "duplicado"]), chunking)
    assert {r["version"] for r in asyncio.run(rag.buscar("consulta"))} == {original.version}
    assert rag.store.insert(updated, chunks[:1], rag.encoder.passages(["nuevo"]), chunking)
    assert rag.ingest(pdf_path, **pdf_metadata)["estado"] == "existente"
    assert {r["version"] for r in asyncio.run(rag.buscar("consulta"))} == {updated.version}


def test_missing_schema_translates_to_unavailable(postgres_url):
    with psycopg.connect(postgres_url) as conn:
        conn.execute("DROP TABLE rag_fragmento, rag_documento, rag_corpus")
    with pytest.raises(RagUnavailableError):
        asyncio.run(provider(postgres_url).buscar("consulta"))

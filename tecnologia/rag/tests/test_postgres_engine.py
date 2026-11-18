"""DB real + encoder controlado SOLO para transacciones y contrato; no métricas RAG."""

import asyncio
from contextlib import contextmanager
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from uuid import uuid4

import numpy as np
import psycopg
import pytest
from psycopg import sql
from pypdf import PdfReader, PdfWriter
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


def test_multiple_pdfs_keep_provenance_when_one_version_is_replaced(
    postgres_url, pdf_path, tmp_path
):
    rag = provider(postgres_url, corpus="s5-h1")
    pages = PdfReader(pdf_path).pages
    original = tmp_path / "convocatoria-v1.pdf"
    revision = tmp_path / "convocatoria-v2.pdf"
    other = tmp_path / "anexo.pdf"
    for path, indices in ((original, (0,)), (revision, (0, 1)), (other, (2,))):
        writer = PdfWriter()
        for index in indices:
            writer.add_page(pages[index])
        writer.write(path)

    def ingest(path, document_id):
        url = f"https://example.org/s5/{path.name}"
        version = sha256(path.read_bytes()).hexdigest()
        result = rag.ingest(
            path, document_id=document_id, title="Documento sintético", source_url=url
        )
        assert result["estado"] == "indexado"
        assert result["version"] == version
        return document_id, version, url

    def citations():
        results = asyncio.run(rag.buscar("documento sintético", limite=5))
        return [
            (row["documento_id"], row["version"], row["fuente_url"], row["pagina"])
            for row in results
        ]

    old_source = ingest(original, "s5-h1-convocatoria")
    other_source = ingest(other, "s5-h1-anexo")
    assert sorted(citations()) == sorted([(*old_source, 1), (*other_source, 1)])

    new_source = ingest(revision, "s5-h1-convocatoria")
    assert new_source[1] != old_source[1]
    assert sorted(citations()) == sorted([(*new_source, 1), (*new_source, 2), (*other_source, 1)])


def test_missing_schema_translates_to_unavailable(postgres_url):
    with psycopg.connect(postgres_url) as conn:
        conn.execute("DROP TABLE rag_fragmento, rag_documento, rag_corpus")
    with pytest.raises(RagUnavailableError):
        asyncio.run(provider(postgres_url).buscar("consulta"))


class CountingEncoder(TestOnlyEncoder):
    """Doble solo de tests: registra cada uso del modelo para probar que no se invoca."""

    def __init__(self):
        self.calls = []

    def passages(self, texts):
        self.calls.append("passages")
        return super().passages(texts)

    def query(self, text):
        self.calls.append("query")
        # TestOnlyEncoder.query delega en self.passages; se llama a la base para que una
        # sola consulta registre una sola entrada y no también "passages".
        return super().passages([text])[0]


def counting_provider(dsn):
    encoder = CountingEncoder()
    return Retriever(Settings(dsn, Path("/no-se-usa-en-test")), encoder=encoder), encoder


def table_counts(dsn):
    with psycopg.connect(dsn) as conn:
        return tuple(
            conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
            for table in ("rag_corpus", "rag_documento", "rag_fragmento")
        )


_CORPUS = (
    "CREATE TABLE rag_corpus (nombre varchar(80) PRIMARY KEY, modelo_firma varchar(64) "
    "NOT NULL, configuracion json NOT NULL, dimension integer NOT NULL)"
)
_DOCUMENTO = (
    "CREATE TABLE rag_documento (corpus varchar(80), documento_id varchar(200), "
    "version varchar(64), titulo text NOT NULL, fuente_url text NOT NULL, paginas integer "
    "NOT NULL, activo boolean NOT NULL, fragmentacion json NOT NULL, "
    "PRIMARY KEY (corpus, documento_id, version))"
)
_FRAGMENTO = (
    "CREATE TABLE rag_fragmento (corpus varchar(80), documento_id varchar(200), "
    "version varchar(64), orden integer, pagina integer NOT NULL, texto text NOT NULL, "
    "embedding vector(384) NOT NULL, PRIMARY KEY (corpus, documento_id, version, orden))"
)
_CORPUS_ROW = "INSERT INTO rag_corpus VALUES ('piloto', %s, '{}', %s)"
_DOCUMENT_ROW = (
    "INSERT INTO rag_documento VALUES ('piloto', 'doc', %s, 't', 'https://example.org/f', 1, "
    "true, '{}')"
)


@contextmanager
def own_schema(postgres_url, statements):
    """Esquema propio de un solo uso con solo `CREATE`; no altera objetos existentes.

    Al terminar se elimina únicamente este esquema, igual que el fixture `postgres_url`.
    """
    parts = urlsplit(postgres_url)
    query = dict(parse_qsl(parts.query))
    query.pop("options", None)
    base = urlunsplit(parts._replace(query=urlencode(query)))
    schema = "henry_test_" + uuid4().hex
    with psycopg.connect(base) as conn:
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
    query["options"] = f"-csearch_path={schema},public"
    scoped = urlunsplit(parts._replace(query=urlencode(query)))
    try:
        with psycopg.connect(scoped) as conn:
            for statement, params in statements:
                conn.execute(statement, params)
        yield scoped
    finally:
        with psycopg.connect(base) as conn:
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


def test_availability_of_empty_migrated_corpus_is_read_only_and_never_uses_model(postgres_url):
    rag, encoder = counting_provider(postgres_url)
    assert asyncio.run(rag.comprobar_disponibilidad()) is None
    assert table_counts(postgres_url) == (0, 0, 0)  # no crea ni siquiera el registro del corpus
    assert encoder.calls == []


def test_availability_with_configured_corpus_without_active_documents(
    postgres_url, pdf_path, pdf_metadata
):
    rag, encoder = counting_provider(postgres_url)
    rag.ingest(pdf_path, **pdf_metadata)
    with psycopg.connect(postgres_url) as conn:
        conn.execute("UPDATE rag_documento SET activo=false")
    encoder.calls.clear()
    assert asyncio.run(rag.comprobar_disponibilidad()) is None
    assert encoder.calls == []


def test_availability_of_populated_corpus_changes_nothing_and_search_encodes_once(
    postgres_url, pdf_path, pdf_metadata
):
    rag, encoder = counting_provider(postgres_url)
    rag.ingest(pdf_path, **pdf_metadata)
    encoder.calls.clear()
    before = table_counts(postgres_url)
    assert asyncio.run(rag.comprobar_disponibilidad()) is None
    assert table_counts(postgres_url) == before and before[2] > 0
    assert encoder.calls == []
    assert asyncio.run(rag.buscar("pregunta"))
    assert encoder.calls == ["query"]  # solo la búsqueda usa el modelo


def test_availability_rejects_incompatible_signature_of_indexed_corpus(
    postgres_url, pdf_path, pdf_metadata
):
    rag, encoder = counting_provider(postgres_url)
    rag.ingest(pdf_path, **pdf_metadata)
    encoder.calls.clear()
    rag.store.signature = "b" * 64
    with pytest.raises(RagUnavailableError):
        asyncio.run(rag.comprobar_disponibilidad())
    assert encoder.calls == []


@pytest.mark.parametrize(
    "tables",
    [
        pytest.param([], id="sin-tablas"),
        pytest.param([_CORPUS, _DOCUMENTO], id="sin-fragmento"),
        pytest.param([_CORPUS, _FRAGMENTO], id="sin-documento"),
    ],
)
def test_availability_fails_for_missing_or_partial_schema(postgres_url, tables):
    statements = [(table, None) for table in tables]
    if _CORPUS in tables:
        statements.append((_CORPUS_ROW, ("a" * 64, 384)))
    if _DOCUMENTO in tables:
        statements.append((_DOCUMENT_ROW, ("c" * 64,)))
    with own_schema(postgres_url, statements) as dsn:
        rag, encoder = counting_provider(dsn)
        with pytest.raises(RagUnavailableError):
            asyncio.run(rag.comprobar_disponibilidad())
        if _DOCUMENTO in tables and _FRAGMENTO not in tables:
            # La lectura previa no sondea rag_fragmento: por eso hace falta la comprobación nueva.
            assert rag.store.has_active_documents() is True
        assert encoder.calls == []


def test_availability_rejects_incompatible_registered_dimension(postgres_url):
    statements = [
        (_CORPUS, None),
        (_DOCUMENTO, None),
        (_FRAGMENTO, None),
        (_CORPUS_ROW, ("a" * 64, 768)),
    ]
    with own_schema(postgres_url, statements) as dsn:
        rag, encoder = counting_provider(dsn)
        with pytest.raises(RagUnavailableError):
            asyncio.run(rag.comprobar_disponibilidad())
        assert encoder.calls == []


def test_concurrent_availability_checks_are_independent(postgres_url, pdf_path, pdf_metadata):
    rag, encoder = counting_provider(postgres_url)
    rag.ingest(pdf_path, **pdf_metadata)
    encoder.calls.clear()

    async def check_all():
        return await asyncio.gather(*(rag.comprobar_disponibilidad() for _ in range(8)))

    assert asyncio.run(check_all()) == [None] * 8
    assert encoder.calls == []


def test_availability_reports_simulated_outage_and_recovers_without_using_model(
    postgres_url, pdf_path, pdf_metadata, monkeypatch
):
    """Caída SIMULADA de conexión; la caída real de la DB es alcance de J3/I3."""
    rag, encoder = counting_provider(postgres_url)
    rag.ingest(pdf_path, **pdf_metadata)
    encoder.calls.clear()
    real_connect = psycopg.connect
    pending = {"failures": 2}

    def flaky(*args, **kwargs):
        if pending["failures"]:
            pending["failures"] -= 1
            raise psycopg.OperationalError("caída simulada")
        return real_connect(*args, **kwargs)

    with monkeypatch.context() as patched:
        patched.setattr(psycopg, "connect", flaky)
        for _ in range(2):
            with pytest.raises(RagUnavailableError):
                asyncio.run(rag.comprobar_disponibilidad())
        assert asyncio.run(rag.comprobar_disponibilidad()) is None
    assert encoder.calls == []

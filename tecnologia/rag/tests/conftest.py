"""Pruebas de Henry: los vectores controlados nunca salen de tests."""

import importlib.util
import json
import os
import re
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from uuid import uuid4

import numpy as np
import psycopg
import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict
from sqlalchemy import create_engine

FIXTURES = Path(__file__).parent / "fixtures"


class WordTokenizer:
    def __call__(self, text, **kwargs):
        return {"offset_mapping": [m.span() for m in re.finditer(r"\S+", text)]}


class TestOnlyEncoder:
    """Doble determinista para transacciones/contrato; no mide recuperación semántica."""

    __test__ = False
    signature = "a" * 64
    metadata = {"tipo": "doble_solo_tests", "dimension": 384}
    tokenizer = WordTokenizer()

    def passages(self, texts):
        result = np.zeros((len(texts), 384), dtype=np.float32)
        result[:, 0] = 1
        return result

    def query(self, text):
        return self.passages([text])[0]


@pytest.fixture
def pdf_metadata():
    data = json.loads((FIXTURES / "api.json").read_text())["documento"]
    return {
        "document_id": data["documento_id"],
        "title": data["titulo"],
        "source_url": data["fuente_url"],
    }


@pytest.fixture
def pdf_path():
    return FIXTURES / "convocatoria-sintetica.pdf"


@pytest.fixture
def postgres_url():
    """Crear solo un esquema propio; nunca borrar tablas ajenas ni una DB completa."""
    dsn = os.environ.get("RAG_TEST_DATABASE_URL", "")
    if not dsn:
        pytest.fail("Prueba PostgreSQL solicitada: falta RAG_TEST_DATABASE_URL; no se omite.")
    dsn = dsn.replace("postgresql+psycopg://", "postgresql://", 1)
    if not conninfo_to_dict(dsn).get("dbname", "").endswith("_test"):
        pytest.fail("Use una DB dedicada cuyo nombre termine en _test.")
    schema = "henry_test_" + uuid4().hex
    with psycopg.connect(dsn) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA public")
        conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
    parts = urlsplit(dsn)
    query = dict(parse_qsl(parts.query))
    query["options"] = f"-csearch_path={schema},public"
    scoped = urlunsplit(parts._replace(query=urlencode(query)))
    migration_file = (
        Path(__file__).resolve().parents[2]
        / "backend"
        / "migrations"
        / "versions"
        / "0002_corpus_rag.py"
    )
    spec = importlib.util.spec_from_file_location("henry_corpus_migration", migration_file)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    engine = create_engine(scoped.replace("postgresql://", "postgresql+psycopg://", 1))
    try:
        with engine.begin() as connection:
            with Operations.context(MigrationContext.configure(connection)):
                migration.upgrade()
        yield scoped
    finally:
        engine.dispose()
        with psycopg.connect(dsn) as conn:
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


@pytest.fixture(scope="session")
def real_encoder():
    from willakuy_rag.embeddings import E5Encoder, ModelManifest

    path = os.environ.get("RAG_TEST_MODEL_MANIFEST")
    if not path:
        pytest.fail("Prueba real solicitada: falta RAG_TEST_MODEL_MANIFEST; no se usa un doble.")
    return E5Encoder(ModelManifest(Path(path)), threads=2)

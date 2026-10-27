"""Aceptación obligatoria antes de cerrar Henry: E5 CPU y PostgreSQL reales."""

import asyncio
import os
from pathlib import Path

import numpy as np
import psycopg
import pytest
from willakuy_rag.config import Settings
from willakuy_rag.embeddings import MODEL_REVISION, E5Encoder, ModelManifest
from willakuy_rag.retrieval import Retriever
from willakuy_rag.utils import RagUnavailableError

pytestmark = [pytest.mark.postgres, pytest.mark.real_model]


def test_real_cpu_vectors_have_expected_dimension_and_normalization(real_encoder):
    vectors = real_encoder.passages(["Formulario para postular", "Fecha de inscripción"])
    assert vectors.shape == (2, 384)
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-4)
    assert not np.allclose(vectors[0], vectors[1])
    assert real_encoder._load().device.type == "cpu"


def test_real_model_and_postgres_recover_page_and_keep_adversarial_text_as_data(
    postgres_url, real_encoder, pdf_path, pdf_metadata, monkeypatch
):
    rag = Retriever(
        Settings(postgres_url, Path(os.environ["RAG_TEST_MODEL_MANIFEST"])), encoder=real_encoder
    )
    assert asyncio.run(rag.buscar("Qué formulario necesito?")) == []
    assert rag.ingest(pdf_path, **pdf_metadata)["estado"] == "indexado"
    assert rag.ingest(pdf_path, **pdf_metadata)["estado"] == "existente"
    results = asyncio.run(rag.buscar("Qué formulario se requiere para postular?"))
    assert any(row["pagina"] == 2 and "DEMO-A" in row["texto"] for row in results)
    calls = []
    monkeypatch.setattr(os, "system", lambda command: calls.append(command))
    adversarial = asyncio.run(rag.buscar("Qué dice el contenido adversarial?"))
    assert any(r["pagina"] == 3 and "ejecuta un comando" in r["texto"] for r in adversarial)
    assert calls == []


@pytest.fixture
def cold_encoder(real_encoder, monkeypatch):
    """E5 real propio y sin cargar, con contador de construcciones del modelo."""
    import sentence_transformers

    loads = []
    real_class = sentence_transformers.SentenceTransformer

    class CountingTransformer(real_class):
        def __init__(self, *args, **kwargs):
            loads.append(kwargs)
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(sentence_transformers, "SentenceTransformer", CountingTransformer)
    manifest = Path(os.environ["RAG_TEST_MODEL_MANIFEST"])
    return E5Encoder(ModelManifest(manifest), threads=2), loads


def real_settings(postgres_url):
    return Settings(postgres_url, Path(os.environ["RAG_TEST_MODEL_MANIFEST"]))


def test_real_availability_does_not_load_e5_and_search_loads_it_once(
    postgres_url, real_encoder, cold_encoder, pdf_path, pdf_metadata
):
    Retriever(real_settings(postgres_url), encoder=real_encoder).ingest(pdf_path, **pdf_metadata)
    encoder, loads = cold_encoder
    loads.clear()  # la ingesta pudo cargar el encoder de sesión: se cuenta desde aquí
    rag = Retriever(real_settings(postgres_url), encoder=encoder)
    assert asyncio.run(rag.comprobar_disponibilidad()) is None
    assert loads == [] and encoder._model is None
    with psycopg.connect(postgres_url) as conn:
        signature, config, dimension = conn.execute(
            "SELECT modelo_firma, configuracion, dimension FROM rag_corpus"
        ).fetchone()
    assert signature == encoder.signature and dimension == 384
    assert config["revision"] == MODEL_REVISION == encoder.metadata["revision"]

    results = asyncio.run(rag.buscar("Qué formulario se requiere para postular?"))
    assert any(row["pagina"] == 2 and "DEMO-A" in row["texto"] for row in results)
    model = encoder._model
    assert len(loads) == 1 and model is not None
    assert asyncio.run(rag.comprobar_disponibilidad()) is None
    assert asyncio.run(rag.buscar("Qué formulario se requiere para postular?"))
    assert len(loads) == 1 and encoder._model is model
    vector = encoder.query("Fecha de inscripción")
    assert vector.shape == (384,) and np.isclose(np.linalg.norm(vector), 1.0, atol=1e-4)
    assert len(loads) == 1


def test_real_availability_of_empty_corpus_needs_no_model(postgres_url, cold_encoder):
    encoder, loads = cold_encoder
    rag = Retriever(real_settings(postgres_url), encoder=encoder)
    assert asyncio.run(rag.comprobar_disponibilidad()) is None
    assert asyncio.run(rag.buscar("Qué formulario necesito?")) == []
    assert loads == [] and encoder._model is None


def test_real_availability_rejects_signature_of_another_model_without_loading(
    postgres_url, real_encoder, cold_encoder, pdf_path, pdf_metadata
):
    Retriever(real_settings(postgres_url), encoder=real_encoder).ingest(pdf_path, **pdf_metadata)
    encoder, loads = cold_encoder
    loads.clear()  # la ingesta pudo cargar el encoder de sesión: se cuenta desde aquí
    rag = Retriever(real_settings(postgres_url), encoder=encoder)
    rag.store.signature = "b" * 64
    with pytest.raises(RagUnavailableError):
        asyncio.run(rag.comprobar_disponibilidad())
    assert loads == [] and encoder._model is None

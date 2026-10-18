"""Aceptación obligatoria antes de cerrar Henry: E5 CPU y PostgreSQL reales."""

import asyncio
import os
from pathlib import Path

import numpy as np
import pytest

from willakuy_rag.config import Settings
from willakuy_rag.retrieval import Retriever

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

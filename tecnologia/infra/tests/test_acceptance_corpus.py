"""Tests unitarios para el runner S5 I1 — entorno corpus documental."""
from __future__ import annotations

import json
import os
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from tecnologia.infra.acceptance_corpus import (
    ARTIFACTS,
    CORPUS_NOMBRE,
    DOC_A_ARCHIVO,
    DOC_A_FUENTE,
    DOC_A_ID,
    DOC_A_TITULO,
    REPO_ROOT,
    _env_preflight,
    escenario_corpus_vacio_antes_de_ingestar,
    escenario_manifiesto_valido,
)


# ---------------------------------------------------------------------------
# Helpers de fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def manifiesto_temporal(tmp_path: Path) -> Path:
    datos = {
        "model_id": "intfloat/multilingual-e5-small",
        "revision": "614241f622f53c4eeff9890bdc4f31cfecc418b3",
        "dimension": 384,
        "normalize": True,
        "query_prefix": "query: ",
        "passage_prefix": "passage: ",
    }
    ruta = tmp_path / "willakuy-model.json"
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    return ruta


# ---------------------------------------------------------------------------
# 1. Preflight detecta variables ausentes
# ---------------------------------------------------------------------------

def test_preflight_sin_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("WILLAKUY_TEST_ADMIN_URL", raising=False)
    monkeypatch.delenv("RAG_MODEL_MANIFEST", raising=False)
    problemas = _env_preflight()
    assert any("WILLAKUY_TEST_ADMIN_URL" in p for p in problemas)
    assert any("RAG_MODEL_MANIFEST" in p for p in problemas)


# ---------------------------------------------------------------------------
# 2. Preflight pasa con variables válidas
# ---------------------------------------------------------------------------

def test_preflight_con_variables_validas(
    monkeypatch: pytest.MonkeyPatch, manifiesto_temporal: Path
) -> None:
    monkeypatch.setenv("WILLAKUY_TEST_ADMIN_URL", "postgresql+psycopg://u:p@127.0.0.1:55432/postgres")
    monkeypatch.setenv("RAG_MODEL_MANIFEST", str(manifiesto_temporal))
    assert _env_preflight() == []


# ---------------------------------------------------------------------------
# 3. Preflight detecta manifiesto inexistente
# ---------------------------------------------------------------------------

def test_preflight_manifiesto_inexistente(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WILLAKUY_TEST_ADMIN_URL", "postgresql+psycopg://u:p@127.0.0.1:55432/postgres")
    monkeypatch.setenv("RAG_MODEL_MANIFEST", "/no/existe/willakuy-model.json")
    problemas = _env_preflight()
    assert any("inexistente" in p for p in problemas)


# ---------------------------------------------------------------------------
# 4. escenario_manifiesto_valido lee dimensión 384
# ---------------------------------------------------------------------------

def test_escenario_manifiesto_valido(
    monkeypatch: pytest.MonkeyPatch, manifiesto_temporal: Path
) -> None:
    monkeypatch.setenv("RAG_MODEL_MANIFEST", str(manifiesto_temporal))
    r = escenario_manifiesto_valido()
    assert r["dimension"] == 384
    assert "multilingual-e5-small" in r["model_id"]


# ---------------------------------------------------------------------------
# 5. escenario_manifiesto_valido falla con dimensión incorrecta
# ---------------------------------------------------------------------------

def test_escenario_manifiesto_dimension_incorrecta(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    datos = {"model_id": "otro", "revision": "abc", "dimension": 768, "normalize": True}
    ruta = tmp_path / "willakuy-model.json"
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    monkeypatch.setenv("RAG_MODEL_MANIFEST", str(ruta))
    with pytest.raises(AssertionError, match="dimension"):
        escenario_manifiesto_valido()


# ---------------------------------------------------------------------------
# 6. escenario_corpus_vacio — subprocess devuelve lista vacía
# ---------------------------------------------------------------------------

def test_escenario_corpus_vacio(monkeypatch: pytest.MonkeyPatch, manifiesto_temporal: Path) -> None:
    monkeypatch.setenv("RAG_MODEL_MANIFEST", str(manifiesto_temporal))
    respuesta_vacia = json.dumps({"consulta": "postulación", "resultados": []})

    mock_resultado = MagicMock()
    mock_resultado.returncode = 0
    mock_resultado.stdout = respuesta_vacia

    with patch("subprocess.run", return_value=mock_resultado):
        r = escenario_corpus_vacio_antes_de_ingestar("postgresql+psycopg://u:p@127.0.0.1:55432/db")
    assert r["corpus_vacio_ok"] is True


# ---------------------------------------------------------------------------
# 7. ARTIFACTS apunta dentro del repositorio
# ---------------------------------------------------------------------------

def test_artifacts_dentro_del_repo() -> None:
    assert str(ARTIFACTS).startswith(str(REPO_ROOT))
    assert "s5" in str(ARTIFACTS)
    assert "corpus" in str(ARTIFACTS)

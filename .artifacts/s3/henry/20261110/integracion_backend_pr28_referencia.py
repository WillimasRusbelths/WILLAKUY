"""EVIDENCIA de referencia, no parte de la suite: backend del PR #28 + ServicioGeneracion de Henry.

Commit exacto del PR #28 usado: 57890b63155f9a3dda7cc6294477e89bb3907bc6 (rama
`codex/s3-j2-api-respuestas`, borrador; no está en `main`). Se exportó con `git archive` a un directorio
temporal fuera del repositorio y se verificó que su árbol es idéntico a ese commit.

DOBLES USADOS (todos solo para esta comprobación):
- Proveedor LLM: `httpx.MockTransport` detrás del `ClienteChatCompletions` REAL de Henry. No hay red ni clave real.
- Recuperador: `RetrieverControlado` del propio PR #28 con fragmentos sintéticos de sus fixtures; el
  `rag.cargar_proveedor` del backend se sustituye por él. No hay PostgreSQL ni E5.
- Base de datos: un DSN inexistente (127.0.0.1:1); el motor no llega a conectar.

LÍMITES: comprueba el contrato HTTP del PR #28 y el mapeo 200/503/504 con el adaptador. No prueba el plazo de
25 s, el cupo bajo concurrencia, CORS, un proveedor real, E5/pgvector ni la fidelidad semántica.

NO SE EJECUTA EN LA SUITE NORMAL: el nombre no empieza por `test_` y `.artifacts/` no está en `testpaths`.
Depende de archivos y paquetes ajenos (`test_respuestas_http`, fixtures `datos`/`assert_schema` de su
`conftest.py`, FastAPI, Starlette), por lo que sin el árbol del PR falla al importar. Para reproducirlo:

    git archive 57890b63155f9a3dda7cc6294477e89bb3907bc6 docs/api tecnologia/rag/tests/fixtures         tecnologia/backend pyproject.toml | tar -x -C "$TMP/pr28"
    cp integracion_backend_pr28_referencia.py "$TMP/pr28/tecnologia/backend/tests/"
    cd "$TMP/pr28"   # entorno con fastapi, pydantic, sqlalchemy, psycopg, pgvector, httpx==0.28.1, pytest
    PYTHONPATH="$PWD/tecnologia/backend/src:$PWD/tecnologia/backend/tests:<repo>/tecnologia/rag/src"         python -m pytest tecnologia/backend/tests/integracion_backend_pr28_referencia.py -q
"""

import json
import os
import sys
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from test_respuestas_http import RetrieverControlado, PATH, listo
from willakuy_backend import rag
from willakuy_backend.api import create_app
from willakuy_backend.config import Settings

# Raíz del repositorio de Henry (este archivo vive en .artifacts/s3/henry/20261110/); si se copia al
# árbol del PR, indique el código del módulo RAG con WILLAKUY_RAG_SRC.
RAG_SRC = os.environ.get("WILLAKUY_RAG_SRC") or str(
    Path(__file__).resolve().parents[4] / "tecnologia" / "rag" / "src"
)
sys.path.insert(0, RAG_SRC)
from willakuy_rag.llm.cliente import ClienteChatCompletions  # noqa: E402
from willakuy_rag.respuestas.adaptador import ServicioGeneracion  # noqa: E402


def chat(contenido, finish="stop"):
    return {
        "model": "doble",
        "choices": [{"finish_reason": finish, "message": {"content": json.dumps(contenido)}}],
        "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
    }


def construir(datos, monkeypatch, manejador):
    retriever = RetrieverControlado(datos["resultados"])
    monkeypatch.setattr(
        rag, "cargar_proveedor", lambda _: rag.ProveedorRag(retriever, RuntimeError)
    )
    llamadas = []

    def con_registro(peticion):
        llamadas.append(json.loads(peticion.content))
        return manejador(peticion)

    def fabrica():
        cliente = ClienteChatCompletions(
            base_url="https://proveedor.example.test/v1",
            modelo="modelo-sintetico",
            api_key="clave-sintetica",
            transporte=httpx.MockTransport(con_registro),
        )
        return ServicioGeneracion(cliente)

    settings = Settings(
        "postgresql+psycopg://demo:test@127.0.0.1:1/test",
        cors_origins=("http://localhost:9000",),
        llm_enabled=True,
    )
    return create_app(settings, respuesta_factory=fabrica), llamadas


def post(app, consulta="requisitos"):
    with TestClient(app) as client:
        listo(client, app)
        return client.post(PATH, json={"consulta": consulta})


def test_respondida_valida_el_esquema_estricto_del_backend(datos, monkeypatch, assert_schema):
    app, llamadas = construir(
        datos,
        monkeypatch,
        lambda p: httpx.Response(
            200, json=chat({"sin_evidencia": False, "afirmaciones": [{"texto": "Dato.", "citas": ["F1"]}]})
        ),
    )
    r = post(app)
    assert r.status_code == 200, r.text
    assert_schema(r.json(), "RespuestaDocumental")
    assert r.json()["estado"] == "respondida"
    assert [f["cita_id"] for f in r.json()["fuentes"]] == ["F1"]
    assert len(llamadas) == 1


def test_abstencion_es_200_sin_fuentes(datos, monkeypatch, assert_schema):
    app, _ = construir(
        datos,
        monkeypatch,
        lambda p: httpx.Response(200, json=chat({"sin_evidencia": True, "afirmaciones": []})),
    )
    r = post(app)
    assert r.status_code == 200 and r.json()["estado"] == "sin_evidencia"
    assert r.json()["fuentes"] == [] and r.json()["afirmaciones"] == []
    assert_schema(r.json(), "RespuestaDocumental")


def test_429_del_proveedor_es_503_con_fuentes(datos, monkeypatch, assert_schema):
    app, llamadas = construir(datos, monkeypatch, lambda p: httpx.Response(429, json={}))
    r = post(app)
    assert r.status_code == 503, r.text
    assert r.json()["codigo"] == "GENERACION_NO_DISPONIBLE"
    assert r.json()["fuentes"], "las fuentes confiables se conservan"
    assert_schema(r.json(), "ErrorGeneracion503")
    assert len(llamadas) == 1  # sin reintento


def test_timeout_del_proveedor_es_504_con_fuentes(datos, monkeypatch, assert_schema):
    def lento(peticion):
        raise httpx.ReadTimeout("x", request=peticion)

    app, llamadas = construir(datos, monkeypatch, lento)
    r = post(app)
    assert r.status_code == 504, r.text
    assert r.json()["codigo"] == "GENERACION_AGOTADA" and r.json()["fuentes"]
    assert_schema(r.json(), "ErrorGeneracion504")
    assert len(llamadas) == 1


def test_cita_falsa_es_503_sin_texto_del_modelo(datos, monkeypatch, assert_schema):
    app, _ = construir(
        datos,
        monkeypatch,
        lambda p: httpx.Response(
            200, json=chat({"sin_evidencia": False, "afirmaciones": [{"texto": "SECRETO-MODELO", "citas": ["F9"]}]})
        ),
    )
    r = post(app)
    assert r.status_code == 503 and "SECRETO-MODELO" not in r.text
    assert_schema(r.json(), "ErrorGeneracion503")


def test_el_prompt_enviado_solo_contiene_los_fragmentos_y_no_la_clave(datos, monkeypatch):
    app, llamadas = construir(
        datos, monkeypatch, lambda p: httpx.Response(200, json=chat({"sin_evidencia": True, "afirmaciones": []}))
    )
    post(app)
    cuerpo = json.dumps(llamadas[0])
    assert "clave-sintetica" not in cuerpo and llamadas[0]["stream"] is False

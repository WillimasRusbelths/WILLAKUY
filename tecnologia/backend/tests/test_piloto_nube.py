import pytest
from fastapi.testclient import TestClient
from willakuy_backend import piloto_nube
from willakuy_backend.config import Settings
from willakuy_rag.utils import RagUnavailableError

from .test_respuestas_http import PATH, entorno, listo  # noqa: F401

URL = "postgresql+psycopg://demo:test@127.0.0.1:1/test"


def _fallar():
    pytest.fail("No debe construir este proveedor")


@pytest.mark.parametrize(
    ("proveedor", "fabrica", "otra"),
    [
        (None, "crear_servicio_gpt", "crear_servicio_groq"),  # GPT es el predeterminado
        ("openai", "crear_servicio_gpt", "crear_servicio_groq"),
        ("groq", "crear_servicio_groq", "crear_servicio_gpt"),
    ],
)
def test_perfil_conecta_el_proveedor_elegido_y_conserva_el_contrato(
    entorno,  # noqa: F811
    monkeypatch,
    proveedor,
    fabrica,
    otra,
):
    _, servicio = entorno
    if proveedor is None:
        monkeypatch.delenv("WILLAKUY_LLM_PROVIDER", raising=False)
    else:
        monkeypatch.setenv("WILLAKUY_LLM_PROVIDER", proveedor)
    monkeypatch.setattr(piloto_nube, fabrica, lambda: servicio)
    monkeypatch.setattr(piloto_nube, otra, _fallar)
    settings = Settings(URL, llm_enabled=True)
    app = piloto_nube.create_app(settings)
    with TestClient(app) as client:
        listo(client, app)
        respuesta = client.post(PATH, json={"consulta": "¿Cuál es el plazo?"})
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "respondida"
    assert respuesta.json()["fuentes"][0]["cita_id"] == "F1"
    assert servicio.cerrado


def test_proveedor_desconocido_no_construye_ninguna_fabrica(monkeypatch):
    monkeypatch.setenv("WILLAKUY_LLM_PROVIDER", "otro")
    monkeypatch.setattr(piloto_nube, "crear_servicio_gpt", _fallar)
    monkeypatch.setattr(piloto_nube, "crear_servicio_groq", _fallar)
    with pytest.raises(RagUnavailableError, match="openai o groq"):
        piloto_nube.crear_servicio_respuesta()


def test_sin_clave_openai_la_generacion_queda_indisponible(entorno, monkeypatch):  # noqa: F811
    monkeypatch.delenv("WILLAKUY_LLM_PROVIDER", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    settings = Settings(URL, llm_enabled=True)
    app = piloto_nube.create_app(settings)
    with TestClient(app) as client:
        listo(client, app)
        respuesta = client.post(PATH, json={"consulta": "¿Cuál es el plazo?"})
    assert respuesta.status_code == 503
    assert respuesta.json()["codigo"] == "GENERACION_NO_DISPONIBLE"

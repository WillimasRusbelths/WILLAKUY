from fastapi.testclient import TestClient
from willakuy_backend import piloto_nube
from willakuy_backend.config import Settings

from .test_respuestas_http import PATH, entorno, listo  # noqa: F401


def test_perfil_groq_conecta_la_fabrica_y_conserva_el_contrato(entorno, monkeypatch):  # noqa: F811
    _, servicio = entorno
    monkeypatch.setattr(piloto_nube, "crear_servicio_groq", lambda: servicio)
    settings = Settings("postgresql+psycopg://demo:test@127.0.0.1:1/test", llm_enabled=True)
    app = piloto_nube.create_app(settings)
    with TestClient(app) as client:
        listo(client, app)
        respuesta = client.post(PATH, json={"consulta": "¿Cuál es el plazo?"})
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "respondida"
    assert respuesta.json()["fuentes"][0]["cita_id"] == "F1"
    assert servicio.cerrado

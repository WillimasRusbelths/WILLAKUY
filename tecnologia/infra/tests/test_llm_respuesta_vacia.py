"""Consulta nativa de I1 con un servidor Ollama falso (dobles, no generacion real)."""

import httpx
import pytest

from tecnologia.infra.llm import preparar_ollama as llm


def cliente(respuesta):
    def handler(request):
        return httpx.Response(200, json=respuesta)

    return httpx.Client(base_url="http://127.0.0.1:11434", transport=httpx.MockTransport(handler))


def test_contenido_vacio_por_tope_de_tokens_no_se_acepta():
    vacio = {"message": {"content": ""}, "done_reason": "length", "eval_count": 256}
    with pytest.raises(llm.ErrorPreparacion, match="num_predict"):
        llm.consultar(cliente(vacio), llm.MODELO_DEFECTO)


def test_contenido_que_no_es_json_sigue_siendo_error_de_esquema():
    texto = {"message": {"content": "no es json"}, "done_reason": "stop"}
    with pytest.raises(llm.ErrorPreparacion, match="esquema"):
        llm.consultar(cliente(texto), llm.MODELO_DEFECTO)

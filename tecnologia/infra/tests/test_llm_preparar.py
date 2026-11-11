"""Preparación del LLM local con un servidor Ollama falso (dobles, no generación real)."""

import json

import httpx
import pytest

from tecnologia.infra.llm import preparar_ollama as llm

MODELO = llm.MODELO_DEFECTO
DIGEST = "65ec06548149" + "0" * 52
URL = "http://127.0.0.1:11434"


def nuevo(modelos, texto="Una cita enlaza una afirmación con su fuente."):
    estado = {"modelos": dict(modelos), "llamadas": [], "texto": texto}

    def handler(request):
        ruta = request.url.path
        estado["llamadas"].append((request.method, ruta))
        if ruta == "/api/version":
            return httpx.Response(200, json={"version": "0.40.13"})
        if ruta == "/api/tags":
            lista = [{"name": n, "digest": d, "size": 1} for n, d in estado["modelos"].items()]
            return httpx.Response(200, json={"models": lista})
        if ruta == "/api/pull":
            estado["modelos"][MODELO] = DIGEST
            return httpx.Response(200, json={"status": "success"})
        if ruta == "/api/chat":
            cuerpo = json.loads(request.content)
            estado["opciones"], estado["formato"] = cuerpo["options"], cuerpo["format"]
            contenido = estado["texto"]
            if not isinstance(contenido, str) or not contenido.startswith("{"):
                contenido = json.dumps({"respuesta": contenido})
            return httpx.Response(
                200,
                json={
                    "message": {"content": contenido},
                    "eval_count": 10,
                    "eval_duration": 1_000_000_000,
                    "load_duration": 500_000_000,
                    "prompt_eval_count": 20,
                    "done_reason": "stop",
                },
            )
        if ruta == "/api/ps":
            item = {"name": MODELO, "size": 100, "size_vram": 100, "context_length": 8192}
            return httpx.Response(200, json={"models": [item]})
        return httpx.Response(404)

    cliente = httpx.Client(base_url=URL, transport=httpx.MockTransport(handler))
    return estado, cliente


def rutas(estado):
    return [ruta for _, ruta in estado["llamadas"]]


def test_modelo_preparado_usa_parametros_del_diseno_y_no_descarga():
    estado, cliente = nuevo({MODELO: DIGEST})
    informe = llm.ejecutar(URL, MODELO, digest_esperado=DIGEST, cliente=cliente)
    assert "/api/pull" not in rutas(estado)
    assert estado["opciones"] == {
        "temperature": 0,
        "seed": 42,
        "num_ctx": 8192,
        "num_predict": 256,
        "num_thread": 2,
    }
    assert estado["formato"] == llm.ESQUEMA
    assert informe["preparacion"]["accion"] == "ya_preparado"
    assert informe["salida_repetible"] is True and informe["contexto_efectivo_ok"] is True
    assert informe["modelo"]["digest"] == DIGEST


def test_modelo_ausente_sin_descargar_falla_sin_tocar_el_registro():
    estado, cliente = nuevo({})
    with pytest.raises(llm.ErrorPreparacion, match="--descargar"):
        llm.ejecutar(URL, MODELO, cliente=cliente)
    assert "/api/pull" not in rutas(estado)


def test_descarga_explicita_se_mide_aparte():
    estado, cliente = nuevo({})
    informe = llm.ejecutar(URL, MODELO, descargar=True, cliente=cliente)
    assert rutas(estado).count("/api/pull") == 1
    assert informe["preparacion"]["accion"] == "descargado"
    assert informe["preparacion"]["preparacion_segundos"] >= 0


def test_digest_distinto_falla_antes_de_consultar():
    estado, cliente = nuevo({MODELO: DIGEST})
    with pytest.raises(llm.ErrorPreparacion, match="digest"):
        llm.ejecutar(URL, MODELO, digest_esperado="f" * 64, cliente=cliente)
    assert "/api/chat" not in rutas(estado)


def test_url_no_local_se_rechaza_sin_llamadas():
    estado, cliente = nuevo({MODELO: DIGEST})
    with pytest.raises(llm.ErrorPreparacion, match="127.0.0.1"):
        llm.ejecutar("http://ejemplo.org:11434", MODELO, cliente=cliente)
    assert estado["llamadas"] == []


def test_salida_fuera_de_esquema_falla():
    _, cliente = nuevo({MODELO: DIGEST}, texto="{no es json")
    with pytest.raises(llm.ErrorPreparacion, match="esquema"):
        llm.ejecutar(URL, MODELO, cliente=cliente)


def test_servidor_caido_falla_sin_exponer_el_error():
    def handler(request):
        raise httpx.ConnectError("clave-SINTETICA-privada", request=request)

    cliente = httpx.Client(base_url=URL, transport=httpx.MockTransport(handler))
    with pytest.raises(llm.ErrorPreparacion) as error:
        llm.ejecutar(URL, MODELO, cliente=cliente)
    assert "clave-SINTETICA" not in str(error.value)

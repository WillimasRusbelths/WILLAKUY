"""Preflight de la aceptación generativa con HTTP y archivos controlados (dobles)."""

import httpx

from tecnologia.infra import acceptance_generacion as ag

MODELO = ag.PERFIL_MODELO
URL = "http://127.0.0.1:11434"
DIGEST = "65ec06548149" + "0" * 52


def cliente(handler):
    return httpx.Client(base_url=URL, transport=httpx.MockTransport(handler))


def ollama(modelos):
    def handler(request):
        if request.url.path == "/api/version":
            return httpx.Response(200, json={"version": "0.40.13"})
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": modelos})
        return httpx.Response(404)

    return handler


def preparar_raiz(tmp_path, *, con_ruta):
    api = tmp_path / ag.API_BACKEND
    api.parent.mkdir(parents=True)
    api.write_text('@router.post("/documentos/responder")' if con_ruta else "sin ruta nueva")
    build = tmp_path / ag.BUILD_FLUTTER
    build.parent.mkdir(parents=True)
    build.write_text("<html></html>")
    return tmp_path


def test_modelo_preparado_aprueba_y_devuelve_digest():
    modelos = [{"name": MODELO, "digest": DIGEST, "size": 986000000}]
    resultado = ag.comprobar_ollama(URL, MODELO, cliente=cliente(ollama(modelos)))
    assert resultado["estado"] == "aprobado"
    assert resultado["digest"] == DIGEST and resultado["modelo"] == MODELO


def test_modelo_ausente_falla_sin_descargar():
    peticiones = []

    def handler(request):
        peticiones.append((request.method, request.url.path))
        return ollama([{"name": "otro:1b", "digest": "x"}])(request)

    resultado = ag.comprobar_ollama(URL, MODELO, cliente=cliente(handler))
    assert resultado["estado"] == "fallido" and "ollama pull" in resultado["detalle"]
    assert all(metodo == "GET" and "/pull" not in ruta for metodo, ruta in peticiones)


def test_ollama_caido_falla_sin_exponer_el_error():
    def handler(request):
        raise httpx.ConnectError("clave-SINTETICA-privada", request=request)

    resultado = ag.comprobar_ollama(URL, MODELO, cliente=cliente(handler))
    assert resultado["estado"] == "fallido"
    assert "clave-SINTETICA" not in str(resultado)


def test_respuesta_invalida_de_ollama_falla():
    def handler(request):
        return httpx.Response(200, json=["no", "es", "un", "objeto"])

    assert ag.comprobar_ollama(URL, MODELO, cliente=cliente(handler))["estado"] == "fallido"


def test_url_no_local_se_rechaza_y_no_se_consulta(tmp_path):
    peticiones = []

    def handler(request):
        peticiones.append(request)
        return httpx.Response(200)

    raiz = preparar_raiz(tmp_path, con_ruta=True)
    resultados = ag.ejecutar_preflight(
        "http://ejemplo.org:11434", MODELO, entorno={}, raiz=raiz, cliente=cliente(handler)
    )
    estados = {item["nombre"]: item["estado"] for item in resultados}
    assert estados["llm_url_local"] == "fallido" and estados["ollama_modelo"] == "bloqueado"
    assert peticiones == []


def test_variable_ausente_falla_y_no_imprime_el_valor(tmp_path):
    assert ag.comprobar_variable("X_AUSENTE", entorno={})["estado"] == "fallido"
    secreto = {"WILLAKUY_TEST_ADMIN_URL": "postgresql+psycopg://u:clave-SINTETICA@h/db"}
    resultado = ag.comprobar_variable("WILLAKUY_TEST_ADMIN_URL", entorno=secreto)
    assert resultado["estado"] == "aprobado" and "clave-SINTETICA" not in str(resultado)
    manifiesto = {"RAG_MODEL_MANIFEST": str(tmp_path / "no-existe.json")}
    assert (
        ag.comprobar_variable("RAG_MODEL_MANIFEST", archivo=True, entorno=manifiesto)["estado"]
        == "fallido"
    )


def test_ruta_responder_ausente_bloquea_y_presente_aprueba(tmp_path):
    sin = ag.comprobar_ruta_responder(preparar_raiz(tmp_path / "a", con_ruta=False))
    con = ag.comprobar_ruta_responder(preparar_raiz(tmp_path / "b", con_ruta=True))
    assert sin["estado"] == "bloqueado" and con["estado"] == "aprobado"


def test_preflight_completo_apto_solo_si_todo_aprueba(tmp_path):
    manifiesto = tmp_path / "willakuy-model.json"
    manifiesto.write_text("{}")
    entorno = {
        "WILLAKUY_TEST_ADMIN_URL": "postgresql+psycopg://u:p@127.0.0.1/db",
        "RAG_MODEL_MANIFEST": str(manifiesto),
    }
    modelos = [{"name": MODELO, "digest": DIGEST, "size": 1}]
    completo = ag.ejecutar_preflight(
        URL,
        MODELO,
        entorno=entorno,
        raiz=preparar_raiz(tmp_path / "ok", con_ruta=True),
        cliente=cliente(ollama(modelos)),
    )
    assert ag.resumir(completo)["apto"] is True
    bloqueado = ag.ejecutar_preflight(
        URL,
        MODELO,
        entorno=entorno,
        raiz=preparar_raiz(tmp_path / "sin", con_ruta=False),
        cliente=cliente(ollama(modelos)),
    )
    resumen = ag.resumir(bloqueado)
    assert resumen["apto"] is False and resumen["conteo"]["bloqueado"] == 1

"""Construcción J2 con proveedores controlados solo en tests; no acredita LLM real."""

import asyncio
import copy
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from fastapi.testclient import TestClient
from willakuy_backend import rag, respuestas
from willakuy_backend.api import create_app
from willakuy_backend.config import Settings

PATH = "/api/v1/documentos/responder"


class RetrieverControlado:
    def __init__(self, fragmentos):
        self.fragmentos = fragmentos
        self.busquedas = []
        self.fallo = False
        self.entrada = None
        self.liberar = None

    async def preparar(self):
        pass

    async def comprobar_disponibilidad(self):
        pass

    async def buscar(self, consulta, limite=5):
        self.busquedas.append((consulta, limite))
        if self.entrada:
            self.entrada.set()
            assert await asyncio.to_thread(self.liberar.wait, 5)
        if self.fallo:
            raise RuntimeError("privado-SINTETICO")
        return copy.deepcopy(self.fragmentos)


class ServicioControlado:
    def __init__(self):
        self.llamadas = []
        self.fallo = None
        self.alterar = None
        self.abstener = False
        self.cerrado = False
        self.entrada = None
        self.liberar = None

    async def responder(self, consulta, fuentes):
        self.llamadas.append((consulta, fuentes))
        if self.entrada:
            self.entrada.set()
            assert await asyncio.to_thread(self.liberar.wait, 5)
        if self.fallo:
            raise self.fallo
        body = {
            "consulta": consulta,
            "estado": "sin_evidencia" if self.abstener else "respondida",
            "afirmaciones": []
            if self.abstener
            else [{"texto": "Ejemplo SINTÉTICO", "citas": ["F1"]}],
            "fuentes": [] if self.abstener else [fuentes[0]],
        }
        if self.alterar:
            self.alterar(body, fuentes)
        return body

    async def cerrar(self):
        self.cerrado = True


@pytest.fixture
def entorno(monkeypatch, datos):
    retriever = RetrieverControlado(datos["resultados"])
    servicio = ServicioControlado()
    monkeypatch.setattr(
        rag, "cargar_proveedor", lambda _: rag.ProveedorRag(retriever, RuntimeError)
    )
    return retriever, servicio


def construir(entorno, *, enabled=True, factory=True):
    _, servicio = entorno
    settings = Settings(
        "postgresql+psycopg://demo:test@127.0.0.1:1/test",
        cors_origins=("http://localhost:9000",),
        llm_enabled=enabled,
    )
    return create_app(settings, respuesta_factory=(lambda: servicio) if factory else None)


def listo(client, app):
    async def esperar():
        await app.state.documental.tarea
        await app.state.generacion.preparacion

    client.portal.call(esperar)


def observar_activa(client, app):
    async def esperar():
        await asyncio.gather(app.state.generacion.activa, return_exceptions=True)

    client.portal.call(esperar)


@pytest.mark.parametrize(
    "body",
    [
        None,
        [],
        {},
        {"consulta": None},
        {"consulta": True},
        {"consulta": 123},
        {"consulta": ""},
        {"consulta": " \n\t"},
        {"consulta": "a" * 501},
        {"consulta": "a", "modelo": "otro"},
    ],
)
def test_entrada_invalida_antes_de_recuperar_o_generar(entorno, body, assert_schema):
    app = construir(entorno)
    with TestClient(app) as client:
        response = client.post(PATH, json=body)
        assert response.status_code == 422
        assert_schema(response.json(), "Error")
        assert response.json()["id_solicitud"] == response.headers["X-Request-ID"]
    assert entorno[0].busquedas == entorno[1].llamadas == []


@pytest.mark.parametrize("query", ["?x=1", "?x=1&x=2"])
def test_no_admite_query_params(entorno, query):
    with TestClient(construir(entorno)) as client:
        assert client.post(PATH + query, json={"consulta": "a"}).status_code == 422
    assert entorno[0].busquedas == []


def test_json_invalido_sin_proveedor(client):
    response = client.post(PATH, content="{", headers={"Content-Type": "application/json"})
    assert response.status_code == 422
    assert client.post(PATH).status_code == 422


@pytest.mark.parametrize("consulta", ["  requisitos  ", " " + "😀" * 500 + " "])
def test_normalizacion_respuesta_fuente_y_cierre(entorno, consulta, assert_schema):
    app = construir(entorno)
    with TestClient(app) as client:
        listo(client, app)
        response = client.post(PATH, json={"consulta": consulta})
        assert response.status_code == 200
        assert_schema(response.json(), "RespuestaDocumental")
        assert response.json()["consulta"] == consulta.strip()
        assert entorno[0].busquedas == [(consulta.strip(), 5)]
        assert len(entorno[1].llamadas) == 1
        assert response.json()["fuentes"][0]["texto"] == entorno[0].fragmentos[0]["texto"]
        assert "puntuacion" not in response.json()["fuentes"][0]
    assert entorno[1].cerrado


def test_corpus_vacio_no_necesita_servicio_y_abstencion_con_distractores(entorno):
    app = construir(entorno)
    with TestClient(app) as client:
        listo(client, app)
        original = entorno[0].fragmentos
        entorno[0].fragmentos = []
        assert client.post(PATH, json={"consulta": "a"}).json() == {
            "consulta": "a",
            "estado": "sin_evidencia",
            "afirmaciones": [],
            "fuentes": [],
        }
        assert entorno[1].llamadas == []
        entorno[0].fragmentos = original
        entorno[1].abstener = True
        body = client.post(PATH, json={"consulta": "a"}).json()
        assert body["estado"] == "sin_evidencia" and body["fuentes"] == []
        assert len(entorno[1].llamadas) == 1


@pytest.mark.parametrize("enabled,factory", [(False, True), (True, False)])
def test_sin_configuracion_devuelve_fuentes_y_preserva_get(entorno, enabled, factory):
    app = construir(entorno, enabled=enabled, factory=factory)
    with TestClient(app) as client:
        listo(client, app)
        response = client.post(PATH, json={"consulta": "a"})
        assert response.status_code == 503
        assert response.json()["codigo"] == "GENERACION_NO_DISPONIBLE"
        assert len(response.json()["fuentes"]) == 1
        assert client.get("/api/v1/documentos/disponibilidad").status_code == 200
        assert client.get("/api/v1/documentos/buscar?q=a").status_code == 200
    assert entorno[1].llamadas == []


@pytest.mark.parametrize(
    "fallo,status", [(RuntimeError("privado"), 503), (TimeoutError("privado"), 504)]
)
def test_fallo_seguro_y_recuperacion_sin_reinicio(entorno, fallo, status, assert_schema):
    app = construir(entorno)
    with TestClient(app) as client:
        listo(client, app)
        entorno[1].fallo = fallo
        response = client.post(PATH, json={"consulta": "a"})
        assert response.status_code == status
        assert_schema(response.json(), "ErrorGeneracion" + str(status))
        assert "privado" not in response.text
        assert len(response.json()["fuentes"]) == 1
        entorno[1].fallo = None
        assert client.post(PATH, json={"consulta": "a"}).status_code == 200
        assert len(entorno[1].llamadas) == 2


@pytest.mark.parametrize(
    "fallo,status,codigo",
    [
        (None, 200, None),
        (RuntimeError("cuota del proveedor de prueba agotada"), 503, "GENERACION_NO_DISPONIBLE"),
        (TimeoutError(), 504, "GENERACION_AGOTADA"),
    ],
    ids=["respuesta", "cuota-proveedor", "tiempo-agotado"],
)
def test_busqueda_y_respuesta_comparten_procedencia(entorno, fallo, status, codigo, assert_schema):
    retriever, servicio = entorno
    servicio.fallo = fallo
    app = construir(entorno)
    with TestClient(app) as client:
        listo(client, app)
        disponibilidad = client.get("/api/v1/documentos/disponibilidad")
        assert disponibilidad.status_code == 200
        assert disponibilidad.json() == {"estado": "disponible"}
        busqueda = client.get("/api/v1/documentos/buscar", params={"q": "formulario"})
        assert busqueda.status_code == 200
        assert_schema(busqueda.json(), "BusquedaDocumental")
        assert busqueda.json()["resultados"] == retriever.fragmentos

        respuesta = client.post(PATH, json={"consulta": "formulario"})
        assert respuesta.status_code == status
        body = respuesta.json()
        assert_schema(body, "RespuestaDocumental" if codigo is None else f"ErrorGeneracion{status}")
        esperado = {"cita_id": "F1", **busqueda.json()["resultados"][0]}
        esperado.pop("puntuacion")
        assert body["fuentes"] == [esperado]
        assert body["fuentes"][0]["pagina"] == 2
        if codigo is None:
            assert body["estado"] == "respondida"
            assert body["afirmaciones"][0]["citas"] == ["F1"]
        else:
            assert body["codigo"] == codigo
            assert body["id_solicitud"] == respuesta.headers["X-Request-ID"]
            assert "afirmaciones" not in body


def test_fallo_rag_no_publica_fuentes_parciales(entorno):
    app = construir(entorno)
    with TestClient(app) as client:
        listo(client, app)
        entorno[0].fallo = True
        response = client.post(PATH, json={"consulta": "a"})
        assert response.status_code == 503 and response.json()["fuentes"] == []
        assert "privado" not in response.text
        assert entorno[1].llamadas == []


@pytest.mark.parametrize(
    "campo,valor",
    [
        ("consulta", "otra"),
        ("estado", "otro"),
        ("afirmaciones", []),
        ("fuentes", []),
        ("campo_extra", "privado"),
    ],
)
def test_salida_incompatible_no_es_respuesta_exitosa(entorno, campo, valor):
    entorno[1].alterar = lambda body, _: body.update({campo: valor})
    app = construir(entorno)
    with TestClient(app) as client:
        listo(client, app)
        response = client.post(PATH, json={"consulta": "a"})
        assert response.status_code == 503
        assert len(response.json()["fuentes"]) == 1
        assert "privado" not in response.text


def test_fuente_fabricada_y_mutacion_del_contexto_no_contaminan_error(entorno):
    def alterar(body, fuentes):
        fuentes[0]["fuente_url"] = "https://example.org/fabricada"
        body["fuentes"] = fuentes

    entorno[1].alterar = alterar
    app = construir(entorno)
    with TestClient(app) as client:
        listo(client, app)
        response = client.post(PATH, json={"consulta": "a"})
        assert response.status_code == 503
        assert "fabricada" not in response.text


def test_deduplica_y_no_acepta_cita_ajena_al_contexto(entorno):
    entorno[0].fragmentos *= 2
    app = construir(entorno)
    with TestClient(app) as client:
        listo(client, app)
        response = client.post(PATH, json={"consulta": "a"})
        assert response.status_code == 200 and len(entorno[1].llamadas[0][1]) == 1
        entorno[1].alterar = lambda body, _: body["afirmaciones"][0].update(citas=["F2"])
        assert client.post(PATH, json={"consulta": "a"}).status_code == 503


def test_cupo_sin_cola_y_validacion_antes_de_ocupada(entorno):
    entrada, liberar = Event(), Event()
    entorno[1].entrada, entorno[1].liberar = entrada, liberar
    app = construir(entorno)
    with TestClient(app) as client, ThreadPoolExecutor(1) as pool:
        listo(client, app)
        primera = pool.submit(client.post, PATH, json={"consulta": "a"})
        try:
            assert entrada.wait(5)
            response = client.post(PATH, json={"consulta": "b"})
            assert response.status_code == 429 and response.json()["fuentes"] == []
            assert client.post(PATH, json={"consulta": ""}).status_code == 422
            assert client.get("/api/v1/documentos/disponibilidad").status_code == 200
            assert len(entorno[1].llamadas) == len(entorno[0].busquedas) == 1
        finally:
            liberar.set()
        assert primera.result(timeout=5).status_code == 200


@pytest.mark.parametrize("fase", ["recuperacion", "servicio"])
def test_plazo_504_no_olvida_trabajo_ni_inicia_llm_tarde(entorno, monkeypatch, fase):
    monkeypatch.setattr(respuestas, "PLAZO_OPERACION", 0.05)
    entrada, liberar = Event(), Event()
    componente = entorno[0] if fase == "recuperacion" else entorno[1]
    componente.entrada, componente.liberar = entrada, liberar
    app = construir(entorno)
    with TestClient(app) as client:
        listo(client, app)
        try:
            response = client.post(PATH, json={"consulta": "a"})
            assert entrada.is_set() and response.status_code == 504
            assert len(response.json()["fuentes"]) == (0 if fase == "recuperacion" else 1)
            assert client.post(PATH, json={"consulta": "b"}).status_code == 429
        finally:
            liberar.set()
        observar_activa(client, app)
        assert len(entorno[1].llamadas) == (0 if fase == "recuperacion" else 1)
        componente.entrada = None
        assert client.post(PATH, json={"consulta": "b"}).status_code == 200


def test_cors_post_origen_permitido_y_rechazado(entorno):
    app = construir(entorno)
    with TestClient(app) as client:
        for origin, esperado in [("http://localhost:9000", 200), ("https://example.org", 400)]:
            response = client.options(
                PATH,
                headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "content-type",
                },
            )
            assert response.status_code == esperado
            if esperado == 200:
                assert response.headers["access-control-allow-origin"] == origin
                assert set(response.headers["access-control-allow-methods"].split(", ")) == {
                    "GET",
                    "POST",
                    "PUT",
                    "DELETE",
                }


def test_salida_tardia_no_se_publica_como_200(entorno, monkeypatch):
    reloj = [0.0]
    monkeypatch.setattr(respuestas, "monotonic", lambda: reloj[0])
    entorno[1].alterar = lambda *_: reloj.__setitem__(0, 26.0)
    app = construir(entorno)
    with TestClient(app) as client:
        listo(client, app)
        response = client.post(PATH, json={"consulta": "a"})
        assert response.status_code == 504
        assert len(response.json()["fuentes"]) == 1


def test_cancelacion_del_consumidor_y_cierre_observan_trabajo(entorno):
    async def escenario():
        entrada, liberar = asyncio.Event(), asyncio.Event()
        cerrado = []

        class Lento(ServicioControlado):
            async def responder(self, consulta, fuentes):
                entrada.set()
                await liberar.wait()
                return await super().responder(consulta, fuentes)

            async def cerrar(self):
                cerrado.append(True)

        ciclo = respuestas.CicloRespuesta(lambda: Lento())
        ciclo.iniciar()
        await ciclo.preparacion

        def cargar():
            return rag.ProveedorRag(entorno[0], RuntimeError)

        solicitud = asyncio.create_task(ciclo.responder(cargar, "a"))
        await asyncio.wait_for(entrada.wait(), 5)
        solicitud.cancel()
        with pytest.raises(asyncio.CancelledError):
            await solicitud
        assert not ciclo.activa.done()
        with pytest.raises(respuestas.FalloGeneracion) as exc:
            await ciclo.responder(cargar, "b")
        assert exc.value.status == 429
        cierre = asyncio.create_task(ciclo.cerrar())
        await asyncio.sleep(0)
        assert not cierre.done() and not cerrado
        liberar.set()
        await asyncio.wait_for(cierre, 5)
        assert cerrado == [True] and ciclo.servicio is None
        with pytest.raises(respuestas.FalloGeneracion) as exc:
            await ciclo.responder(cargar, "b")
        assert exc.value.status == 503

    asyncio.run(escenario())


def test_fabrica_fallida_no_rompe_rag_y_cierre_fallido_libera_engine(entorno, monkeypatch):
    from types import SimpleNamespace

    disposals = []
    monkeypatch.setattr(
        "willakuy_backend.api.create_engine",
        lambda *a, **k: SimpleNamespace(dispose=lambda: disposals.append(True)),
    )

    def fallar():
        raise RuntimeError("privado-SINTETICO")

    settings = Settings("postgresql+psycopg://demo:test@127.0.0.1:1/test", llm_enabled=True)
    app = create_app(settings, respuesta_factory=fallar)
    with TestClient(app) as client:
        listo(client, app)
        response = client.post(PATH, json={"consulta": "a"})
        assert response.status_code == 503 and "privado" not in response.text
        assert client.get("/api/v1/documentos/disponibilidad").status_code == 200
    assert disposals == [True]

    async def cerrar():
        raise RuntimeError("fallo de cierre controlado")

    entorno[1].cerrar = cerrar
    app = create_app(settings, respuesta_factory=lambda: entorno[1])
    with pytest.raises(RuntimeError, match="fallo de cierre controlado"):
        with TestClient(app) as client:
            listo(client, app)
    assert disposals == [True, True]

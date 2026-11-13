"""Ciclo HTTP con proveedores controlados solo en tests; no acredita E5 real."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from threading import Event, get_ident
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from willakuy_backend import rag
from willakuy_backend.api import create_app
from willakuy_backend.config import Settings


class RetrieverControlado:
    def __init__(self, *, entrada=None, liberar=None, error=None):
        self.entrada = entrada
        self.liberar = liberar
        self.error = error
        self.preparaciones = 0
        self.comprobaciones = 0
        self.busquedas = 0
        self.db_disponible = True

    async def preparar(self):
        self.preparaciones += 1
        if self.entrada:
            self.entrada.set()
        if self.liberar:
            assert await asyncio.to_thread(self.liberar.wait, 5), "No se liberó el test"
        if self.error:
            raise self.error

    async def comprobar_disponibilidad(self):
        self.comprobaciones += 1
        if not self.db_disponible:
            raise RuntimeError("dsn-SINTETICO-privado")

    async def buscar(self, consulta, limite=5):
        self.busquedas += 1
        if not self.db_disponible:
            raise rag.ServicioRagNoDisponible
        return []


def construir(monkeypatch, retriever):
    llamadas = []

    def cargar(_ruta):
        llamadas.append(get_ident())
        return rag.ProveedorRag(retriever, rag.ServicioRagNoDisponible)

    monkeypatch.setattr(rag, "cargar_proveedor", cargar)
    app = create_app(Settings("postgresql+psycopg://demo:test@127.0.0.1:1/test"))
    return app, llamadas


def esperar(client, app):
    async def listo():
        await asyncio.wait_for(asyncio.shield(app.state.documental.tarea), 5)

    client.portal.call(listo)


def test_preparacion_lenta_no_bloquea_get_ni_validacion(monkeypatch, assert_schema):
    entrada, liberar = Event(), Event()
    doble = RetrieverControlado(entrada=entrada, liberar=liberar)
    app, llamadas = construir(monkeypatch, doble)
    with TestClient(app) as client:
        try:
            assert entrada.wait(5)
            for path in ["disponibilidad", "buscar?q=requisitos"]:
                response = client.get("/api/v1/documentos/" + path)
                assert response.status_code == 503
                assert_schema(response.json(), "Error")
            for path in ["buscar", "buscar?q=", "buscar?q=a&q=b", "disponibilidad?x=1&x=2"]:
                assert client.get("/api/v1/documentos/" + path).status_code == 422
            assert doble.busquedas == doble.comprobaciones == 0
            assert len(llamadas) == doble.preparaciones == 1
        finally:
            liberar.set()
        esperar(client, app)
        assert client.get("/api/v1/documentos/disponibilidad").status_code == 200


def test_fabrica_bloqueada_fuera_del_event_loop(monkeypatch):
    entrada, liberar = Event(), Event()
    hilos = []

    def cargar(_ruta):
        hilos.append(get_ident())
        entrada.set()
        assert liberar.wait(5)
        return rag.ProveedorRag(RetrieverControlado(), RuntimeError)

    monkeypatch.setattr(rag, "cargar_proveedor", cargar)
    app = create_app(Settings("postgresql+psycopg://demo:test@127.0.0.1:1/test"))
    with TestClient(app) as client:
        try:
            assert entrada.wait(5)
            assert client.get("/api/v1/documentos/disponibilidad").status_code == 503
            assert hilos[0] != client.portal.call(get_ident)
        finally:
            liberar.set()
        esperar(client, app)
        assert client.get("/api/v1/documentos/disponibilidad").status_code == 200


def test_reutilizacion_corpus_vacio_y_recuperacion_db_sin_preparar(monkeypatch, assert_schema):
    doble = RetrieverControlado()
    app, llamadas = construir(monkeypatch, doble)
    with TestClient(app) as client:
        esperar(client, app)
        for disponible in [True, False, True]:
            doble.db_disponible = disponible
            response = client.get("/api/v1/documentos/disponibilidad")
            assert response.status_code == (200 if disponible else 503)
            assert_schema(response.json(), "Salud" if disponible else "Error")
            assert "privado" not in response.text
            response = client.get("/api/v1/documentos/buscar?q=requisitos")
            assert response.status_code == (200 if disponible else 503)
            if disponible:
                assert response.json() == {"consulta": "requisitos", "resultados": []}
        assert doble.preparaciones == len(llamadas) == 1
        assert doble.comprobaciones == 3


@pytest.mark.parametrize("etapa", ["fabrica", "preparar"])
def test_fallo_seguro_sin_proveedor_parcial_ni_reintento(monkeypatch, etapa, assert_schema, caplog):
    doble = RetrieverControlado(error=RuntimeError("secreto-SINTETICO"))
    app, llamadas = construir(monkeypatch, doble)
    if etapa == "fabrica":

        def fallar(_ruta):
            llamadas.append(get_ident())
            raise RuntimeError("secreto-SINTETICO")

        monkeypatch.setattr(rag, "cargar_proveedor", fallar)
    with TestClient(app) as client:
        esperar(client, app)
        assert app.state.documental.estado == "fallido"
        assert app.state.documental.proveedor is None
        for path in ["disponibilidad", "buscar?q=a", "disponibilidad"]:
            response = client.get("/api/v1/documentos/" + path)
            assert response.status_code == 503
            assert_schema(response.json(), "Error")
            assert "secreto-SINTETICO" not in response.text + caplog.text
        assert len(llamadas) == 1


def test_cierre_espera_preparacion_e_impide_publicacion_tardia(monkeypatch):
    async def escenario():
        entrada, liberar = asyncio.Event(), asyncio.Event()
        observados = []

        class Lento(RetrieverControlado):
            async def preparar(self):
                entrada.set()
                await liberar.wait()
                observados.append("fin")

        monkeypatch.setattr(
            rag, "cargar_proveedor", lambda _: rag.ProveedorRag(Lento(), RuntimeError)
        )
        ciclo = rag.CicloDocumental(None)
        ciclo.iniciar()
        ciclo.iniciar()
        await asyncio.wait_for(entrada.wait(), 5)
        cierre = asyncio.create_task(ciclo.cerrar())
        await asyncio.sleep(0)
        assert not cierre.done()
        assert ciclo.estado == "cerrando"
        with pytest.raises(rag.ServicioRagNoDisponible):
            ciclo.obtener()
        liberar.set()
        await asyncio.wait_for(cierre, 5)
        assert observados == ["fin"] and ciclo.proveedor is None
        ciclo.iniciar()
        assert ciclo.estado == "cerrando" and ciclo.tarea.done()

    asyncio.run(escenario())


def test_lifespans_aislados_y_dispose_despues_del_trabajo(monkeypatch):
    entrada, liberar = Event(), Event()
    doble = RetrieverControlado(entrada=entrada, liberar=liberar)
    app, llamadas = construir(monkeypatch, doble)
    disposals = []
    monkeypatch.setattr(
        "willakuy_backend.api.create_engine",
        lambda *a, **k: SimpleNamespace(
            dialect=SimpleNamespace(name="postgresql"),
            dispose=lambda: disposals.append("dispose"),
        ),
    )

    with ThreadPoolExecutor(1) as pool:
        with TestClient(app) as client:
            try:
                assert entrada.wait(5)
                assert not disposals
                assert client.get("/api/v1/documentos/disponibilidad").status_code == 503
            finally:
                # Liberar desde otro hilo; __exit__ debe observar la tarea antes
                # de dispose. La prueba de barrera anterior comprueba la espera.
                pool.submit(liberar.set).result(timeout=5)
        assert disposals == ["dispose"]
    with TestClient(app) as client:
        esperar(client, app)
        assert client.get("/api/v1/documentos/disponibilidad").status_code == 200
    assert len(llamadas) == 2 and disposals == ["dispose", "dispose"]


@pytest.mark.parametrize("metodo", ["preparar", "comprobar_disponibilidad", "buscar"])
def test_cargador_rechaza_ciclo_incompleto_o_sin_async(monkeypatch, metodo):
    doble = RetrieverControlado()
    setattr(doble, metodo, lambda: None)
    modulo = SimpleNamespace(RagUnavailableError=RuntimeError, crear=lambda: doble)
    monkeypatch.setattr(rag, "import_module", lambda _: modulo)
    with pytest.raises(rag.ServicioRagNoDisponible):
        rag.cargar_proveedor("willakuy_rag.retrieval:crear")

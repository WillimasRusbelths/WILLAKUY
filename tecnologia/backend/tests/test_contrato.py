import copy
import json

import pytest
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator, FormatChecker
from openapi_spec_validator import validate
from willakuy_backend.api import get_rag_loader
from willakuy_backend.config import Settings
from willakuy_backend.rag import ProveedorRag, ServicioRagNoDisponible, cargar_proveedor


class RagUnavailableError(Exception):
    """Doble de la excepcion de Henry, exclusivamente en tests."""


class RetrieverPrueba:
    def __init__(self, resultados=(), error=None):
        self.resultados = [] if resultados == () else resultados
        self.error = error
        self.llamadas = []

    async def preparar(self):
        pass

    async def comprobar_disponibilidad(self):
        pass

    async def buscar(self, consulta, limite=5):
        self.llamadas.append((consulta, limite))
        if self.error:
            raise self.error
        return self.resultados


def inyectar(app, doble):
    app.dependency_overrides[get_rag_loader] = lambda: (
        lambda: ProveedorRag(doble, RagUnavailableError)
    )


def test_contrato_versionado_y_ejemplos(contrato):
    validate(contrato)
    ejemplos = 0
    for operaciones in contrato["paths"].values():
        for operacion in operaciones.values():
            mensajes = list(operacion["responses"].values())
            if "requestBody" in operacion:
                mensajes.append(operacion["requestBody"])
            for mensaje in mensajes:
                contenido = mensaje["content"]["application/json"]
                valores = (
                    [contenido["example"]]
                    if "example" in contenido
                    else [ejemplo["value"] for ejemplo in contenido["examples"].values()]
                )
                validador = Draft202012Validator(
                    {**contenido["schema"], "components": contrato["components"]},
                    format_checker=FormatChecker(),
                )
                for valor in valores:
                    validador.validate(valor)
                    ejemplos += 1
    assert ejemplos == 31


def test_openapi_generado(app, contrato):
    generado = app.openapi()
    validate(generado)
    publicadas = {
        (ruta, metodo): operacion
        for ruta, operaciones in contrato["paths"].items()
        for metodo, operacion in operaciones.items()
        if operacion.get("x-estado") != "planificada"
    }
    rutas_reales = {
        (ruta, metodo): operacion
        for ruta, operaciones in generado["paths"].items()
        for metodo, operacion in operaciones.items()
    }
    assert rutas_reales.keys() == publicadas.keys()
    for clave, requerido in publicadas.items():
        actual = rutas_reales[clave]
        assert actual["operationId"] == requerido["operationId"]
        assert set(requerido["responses"]) <= set(actual["responses"])
        assert {p["name"] for p in requerido.get("parameters", [])} == {
            p["name"] for p in actual.get("parameters", [])
        }
        if "422" in actual["responses"]:
            assert actual["responses"]["422"]["content"]["application/json"]["schema"] == {
                "$ref": "#/components/schemas/Error"
            }


def test_contrato_asistente_plazas_limites_y_resultados(contrato, datos):
    post = contrato["paths"]["/api/v1/asistente/plazas"]["post"]
    solicitud = post["requestBody"]["content"]["application/json"]["schema"]
    entrada = Draft202012Validator({**solicitud, "components": contrato["components"]})
    assert entrada.is_valid({"consulta": "  " + "á" * 500 + "\n"})
    for invalida in (
        {"consulta": "á" * 501},
        {"consulta": " \n"},
        {"consulta": 1},
        {"consulta": "a", "ugel": "A"},
        {},
    ):
        assert not entrada.is_valid(invalida)

    exito = post["responses"]["200"]["content"]["application/json"]
    salida = Draft202012Validator({**exito["schema"], "components": contrato["components"]})
    ejemplos = {nombre: ejemplo["value"] for nombre, ejemplo in exito["examples"].items()}
    listado = ejemplos["listado"]
    assert not salida.is_valid({**listado, "operacion": "detalle"})
    assert not salida.is_valid({**ejemplos["no_soportada"], "datos": {}})
    publicas = {
        plaza["id"]: {k: v for k, v in plaza.items() if k != "publica"}
        for plaza in datos["plazas"]
        if plaza["publica"]
    }
    assert listado["datos"]["plazas"] == [publicas["demo-001"]]
    assert ejemplos["detalle"]["datos"] == publicas["demo-vencida"]


@pytest.mark.parametrize(
    "params",
    [
        {},
        {"q": ""},
        {"q": " \n\t"},
        {"q": "a" * 501},
        {"q": "a", "limite": 0},
        {"q": "a", "limite": 6},
        {"q": "a", "limite": "1.0"},
        {"q": "a", "limite": "no"},
        [("q", "a"), ("q", "b")],
        [("q", "a"), ("limite", "1"), ("limite", "2")],
    ],
)
def test_busqueda_invalida_sin_modelo(client, params, assert_schema):
    response = client.get("/api/v1/documentos/buscar", params=params)
    assert response.status_code == 422
    assert_schema(response.json(), "Error")
    assert response.json()["codigo"] == "ENTRADA_INVALIDA"
    assert response.json()["id_solicitud"] == response.headers["X-Request-ID"]


@pytest.mark.parametrize("q,limite", [("a", 1), ("a" * 500, 5), (" requisitos ", 5)])
def test_busqueda_conserva_evidencia(app, client, datos, assert_schema, q, limite):
    doble = RetrieverPrueba(datos["resultados"])
    inyectar(app, doble)
    response = client.get("/api/v1/documentos/buscar", params={"q": q, "limite": limite})
    assert response.status_code == 200
    assert_schema(response.json(), "BusquedaDocumental")
    assert response.json() == {"consulta": q, "resultados": datos["resultados"]}
    assert doble.llamadas == [(q, limite)]


def test_corpus_vacio_no_fallo(app, client, assert_schema):
    inyectar(app, RetrieverPrueba())
    response = client.get("/api/v1/documentos/buscar?q=requisitos")
    assert response.status_code == 200
    assert response.json() == {"consulta": "requisitos", "resultados": []}
    assert_schema(response.json(), "BusquedaDocumental")


@pytest.mark.parametrize(
    "error,status", [(ValueError("privado"), 422), (RagUnavailableError("clave"), 503)]
)
def test_errores_proveedor(app, client, error, status, assert_schema):
    inyectar(app, RetrieverPrueba(error=error))
    response = client.get("/api/v1/documentos/buscar?q=requisitos")
    assert response.status_code == status
    assert_schema(response.json(), "Error")
    assert "privado" not in response.text and "clave" not in response.text


@pytest.mark.parametrize(
    "campo,valor",
    [
        ("pagina", 0),
        ("pagina", "2"),
        ("version", "incorrecto"),
        ("fuente_url", "javascript:alert(1)"),
        ("puntuacion", float("nan")),
    ],
)
def test_salida_rag_incompatible(app, client, datos, campo, valor, assert_schema):
    resultados = copy.deepcopy(datos["resultados"])
    resultados[0][campo] = valor
    inyectar(app, RetrieverPrueba(resultados))
    response = client.get("/api/v1/documentos/buscar?q=requisitos")
    assert response.status_code == 503
    assert_schema(response.json(), "Error")
    assert "resultados" not in response.json()


def test_salida_incompleta_y_limite(app, client, datos):
    resultados = copy.deepcopy(datos["resultados"])
    del resultados[0]["texto"]
    for salida in [resultados, datos["resultados"] * 2, None, {}]:
        inyectar(app, RetrieverPrueba(salida))
        assert client.get("/api/v1/documentos/buscar?q=a&limite=1").status_code == 503


def test_proveedor_ausente_y_db_caida(client, assert_schema):
    for path in [
        "/api/v1/documentos/buscar?q=a",
        "/api/v1/documentos/disponibilidad",
        "/api/v1/salud",
        "/api/v1/catalogos",
        "/api/v1/plazas",
        "/api/v1/plazas/id",
    ]:
        response = client.get(path)
        assert response.status_code == 503
        assert_schema(response.json(), "Error")
        assert "secreto-test" not in response.text
        assert "127.0.0.1" not in response.text


@pytest.mark.parametrize("pagina", ["0", "-1", "1.0", "no"])
def test_pagina_invalida_sin_acceso_db(client, pagina):
    assert client.get("/api/v1/plazas", params={"pagina": pagina}).status_code == 422


@pytest.mark.parametrize(
    "path", ["salud", "catalogos", "plazas", "plazas/demo", "documentos/disponibilidad"]
)
def test_parametros_repetidos(client, path):
    assert client.get(f"/api/v1/{path}?pagina=1&pagina=2").status_code == 422


def test_configuracion_sin_secretos(monkeypatch):
    for value in [None, "postgresql://demo:privado@host/db", "sqlite:///privado", "privado"]:
        if value is None:
            monkeypatch.delenv("DATABASE_URL", raising=False)
        else:
            monkeypatch.setenv("DATABASE_URL", value)
        with pytest.raises(RuntimeError) as exc:
            Settings.from_env()
        assert "privado" not in str(exc.value)
        assert "DATABASE_URL" in str(exc.value)


def test_cargador_no_acepta_proveedores_fuera_del_paquete():
    for factory in [None, "tests:doble", "os:system"]:
        with pytest.raises(ServicioRagNoDisponible):
            cargar_proveedor(factory)


def test_inyeccion_cargador_real(monkeypatch):
    from types import SimpleNamespace

    from willakuy_backend import rag

    doble = RetrieverPrueba()
    modulo = SimpleNamespace(RagUnavailableError=RagUnavailableError, crear=lambda: doble)
    nombres = []

    def importar(nombre):
        nombres.append(nombre)
        return modulo

    monkeypatch.setattr(rag, "import_module", importar)
    proveedor = cargar_proveedor("willakuy_rag.retrieval:crear")
    assert proveedor.retriever is doble
    assert proveedor.error_no_disponible is RagUnavailableError
    assert set(nombres) == {"willakuy_rag.retrieval"}


def test_404_uniforme(client, assert_schema):
    response = client.get("/no-existe")
    assert response.status_code == 404
    assert_schema(response.json(), "Error")
    assert json.loads(response.text)["codigo"] == "NO_ENCONTRADO"


def test_fabrica_fallida_no_reintentada_por_get_y_recuperada_al_reiniciar(app, monkeypatch):
    from willakuy_backend import rag

    llamadas = []

    def cargar(_ruta):
        llamadas.append(1)
        if len(llamadas) == 1:
            raise ServicioRagNoDisponible
        return ProveedorRag(RetrieverPrueba(), RagUnavailableError)

    monkeypatch.setattr(rag, "cargar_proveedor", cargar)

    async def esperar():
        await app.state.documental.tarea

    with TestClient(app) as client:
        client.portal.call(esperar)
        for path in ["buscar?q=a", "buscar?q=b", "disponibilidad"]:
            assert client.get("/api/v1/documentos/" + path).status_code == 503
        assert len(llamadas) == 1
    # Nuevo lifespan: misma aplicación/configuración, nuevo intento del proceso.
    with TestClient(app) as client:
        client.portal.call(esperar)
        assert client.get("/api/v1/documentos/disponibilidad").status_code == 200
        assert client.get("/api/v1/documentos/buscar?q=a").status_code == 200
        assert client.get("/api/v1/documentos/buscar?q=b").status_code == 200
    assert len(llamadas) == 2


def test_error_inesperado_no_expone_datos(app, client, assert_schema):
    inyectar(app, RetrieverPrueba(error=RuntimeError("secreto-interno")))
    response = client.get("/api/v1/documentos/buscar?q=a")
    assert response.status_code == 500
    assert_schema(response.json(), "Error")
    assert "secreto-interno" not in response.text

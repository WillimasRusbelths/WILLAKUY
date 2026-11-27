"""Valida el borrador de 2.1 y sus ejemplos sintéticos."""

from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator, FormatChecker, ValidationError
from openapi_spec_validator import validate

RUTA = Path(__file__).resolve().parents[3] / "docs/api/catalogo-piloto.openapi.yaml"
BORRADOR = yaml.safe_load(RUTA.read_text(encoding="utf-8"))
RESUMEN = {
    "id": "demo-convocatoria",
    "titulo": "Convocatoria sintética DEMO",
    "tipo": "Convocatoria",
    "fecha_publicacion": "2026-11-26",
    "ugel": None,
    "fuente_url": "https://example.org/convocatoria.pdf",
    "version": "ab" * 32,
}


def validar_dato(schema, dato):
    Draft202012Validator(
        {"$ref": f"#/components/schemas/{schema}", "components": BORRADOR["components"]},
        format_checker=FormatChecker(),
    ).validate(dato)


def test_borrador_y_errores_compatibles(contrato):
    validate(BORRADOR)
    for grupo, definiciones in BORRADOR["components"].items():
        for nombre, definicion in definiciones.items():
            assert contrato["components"][grupo][nombre] == definicion
    for ruta, operacion in BORRADOR["paths"].items():
        assert contrato["paths"][ruta] == operacion
    listado = BORRADOR["paths"]["/api/v1/publicaciones"]["get"]
    assert {p["name"] for p in listado["parameters"]} == {"q", "tipo", "anio", "ugel", "pagina"}
    resolucion = BORRADOR["paths"]["/api/v1/publicaciones/desde-documento"]["get"]
    assert {p["name"] for p in resolucion["parameters"] if p["required"]} == {
        "documento_id",
        "version",
    }
    assert set(resolucion["responses"]) == {"200", "404", "422", "503"}


def test_pagina_fuera_de_rango_y_listado_con_resultados():
    validar_dato("PaginaPublicaciones", {"items": [RESUMEN], "pagina": 1, "tamano": 20, "total": 1})
    validar_dato("PaginaPublicaciones", {"items": [], "pagina": 2, "tamano": 20, "total": 1})
    validar_dato("OpcionesPublicaciones", {"tipos": ["Convocatoria"], "anios": [2026], "ugels": []})


def test_ficha_con_fe_de_erratas_y_resumen_sin_recursion():
    correccion = {
        **RESUMEN,
        "id": "demo-fe-de-erratas",
        "tipo": "Fe de erratas",
        "fuente_url": "https://example.org/fe-de-erratas.pdf",
        "version": "cd" * 32,
    }
    validar_dato("FichaPublicacion", {**RESUMEN, "relacionadas": [correccion]})
    with pytest.raises(ValidationError):
        validar_dato("ResumenPublicacion", {**correccion, "relacionadas": []})


@pytest.mark.parametrize(
    "cambio",
    [
        {"fuente_url": "https://demo:clave@example.org/a.pdf"},
        {"fuente_url": "file:///a.pdf"},
        {"fecha_publicacion": "2026-02-30"},
        {"version": "hash no válido"},
        {"ugel": ""},
        {"id": "../privada"},
        {"id": "opciones"},
        {"id": "desde-documento"},
    ],
)
def test_rechaza_metadatos_invalidos(cambio):
    with pytest.raises(ValidationError):
        validar_dato("ResumenPublicacion", {**RESUMEN, **cambio})


@pytest.mark.parametrize(
    "ruta,params",
    [
        ("", {"pagina": "0"}),
        ("", {"pagina": "1.0"}),
        ("", {"anio": "10000"}),
        ("", {"q": " "}),
        ("", [("ugel", "Huanta"), ("ugel", "Huamanga")]),
        ("/desde-documento", {"documento_id": "doc-demo", "version": "sin-hash"}),
        ("/desde-documento", {"version": "a" * 64}),
        ("/ficha.invalida", {}),
    ],
)
def test_api_rechaza_entrada_invalida_sin_postgres(client, ruta, params):
    respuesta = client.get("/api/v1/publicaciones" + ruta, params=params)
    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "ENTRADA_INVALIDA"
    assert respuesta.json()["id_solicitud"] == respuesta.headers["X-Request-ID"]


def test_api_catalogo_indica_fallo_de_postgres(client):
    respuesta = client.get("/api/v1/publicaciones/opciones")
    assert respuesta.status_code == 503
    assert respuesta.json()["codigo"] == "SERVICIO_NO_DISPONIBLE"

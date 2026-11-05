"""Ejemplos de J1; valida el borrador, sin implementar ni invocar el POST."""

import copy
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker, ValidationError
from openapi_spec_validator import validate
from willakuy_backend.schemas import validar_fuente

ROOT = Path(__file__).resolve().parents[3]
BORRADOR = json.loads(
    (Path(__file__).parent / "fixtures/respuesta-documental/contrato.openapi.json").read_text(
        encoding="utf-8"
    )
)
POST = BORRADOR["paths"]["/api/v1/documentos/responder"]["post"]
EJEMPLOS = [
    (status, name, content["schema"], example["value"])
    for status, response in POST["responses"].items()
    for content in response["content"].values()
    for name, example in content["examples"].items()
]


def comprobar(value, schema):
    Draft202012Validator(
        {**schema, "components": BORRADOR["components"]}, format_checker=FormatChecker()
    ).validate(value)


def test_borrador_valido_y_error_previo_conservado(contrato):
    validate(BORRADOR)
    assert BORRADOR["components"]["schemas"]["Error"] == contrato["components"]["schemas"]["Error"]
    assert set(POST["responses"]) == {"200", "422", "429", "503", "504"}
    assert BORRADOR["x-sintetico"] is True
    assert set(contrato["paths"]["/api/v1/documentos/responder"]) == {"post"}
    assert len(contrato["paths"]) == 7


@pytest.mark.parametrize("status,name,schema,example", EJEMPLOS)
def test_ejemplos_de_respuesta_y_fuentes_sinteticas(status, name, schema, example, datos):
    comprobar(example, schema)
    sources = example.get("fuentes", [])
    ids = [source["cita_id"] for source in sources]
    assert len(ids) == len(set(ids))
    for source in sources:
        document = datos["documento"]
        for key in ("documento_id", "titulo", "version", "fuente_url"):
            assert source[key] == document[key]
        assert source["texto"] == document["paginas"][source["pagina"] - 1]["texto"]
        assert validar_fuente(source["fuente_url"]) == source["fuente_url"]
    if status == "200":
        used = {ref for claim in example["afirmaciones"] for ref in claim["citas"]}
        assert used == set(ids)
    else:
        assert (
            example["codigo"]
            == {
                "422": "ENTRADA_INVALIDA",
                "429": "GENERACION_OCUPADA",
                "503": "GENERACION_NO_DISPONIBLE",
                "504": "GENERACION_AGOTADA",
            }[status]
        )


def test_ejemplo_de_solicitud():
    content = POST["requestBody"]["content"]["application/json"]
    for example in content["examples"].values():
        comprobar(example["value"], content["schema"])


@pytest.mark.parametrize(
    "consulta", ["a", "a" * 500, "😀" * 500, "  requisitos  ", " " + "a" * 500 + " "]
)
def test_forma_de_entrada_tras_normalizacion_acordada(consulta):
    # Se valida el objeto normalizado definido por J1; el endpoint aún no existe.
    comprobar({"consulta": consulta.strip()}, {"$ref": "#/components/schemas/SolicitudRespuesta"})


@pytest.mark.parametrize(
    "body",
    [
        {},
        None,
        [],
        {"consulta": None},
        {"consulta": 1},
        {"consulta": True},
        {"consulta": ""},
        {"consulta": " \n\t"},
        {"consulta": "a" * 501},
        {"consulta": "requisitos", "modelo": "externo"},
    ],
)
def test_entradas_fuera_de_contrato(body):
    with pytest.raises(ValidationError):
        comprobar(body, {"$ref": "#/components/schemas/SolicitudRespuesta"})


@pytest.mark.parametrize(
    "path,value",
    [
        (("estado",), "otro"),
        (("afirmaciones",), []),
        (("afirmaciones", 0, "texto"), " " * 3),
        (("afirmaciones", 0, "texto"), "a" * 401),
        (("afirmaciones", 0, "citas"), []),
        (("afirmaciones", 0, "citas"), ["F1", "F1"]),
        (("afirmaciones", 0, "citas"), ["F6"]),
        (("fuentes",), []),
        (("fuentes", 0, "pagina"), 0),
        (("fuentes", 0, "pagina"), "2"),
        (("fuentes", 0, "pagina"), True),
        (("fuentes", 0, "version"), "hash-inventado"),
        (("fuentes", 0, "fuente_url"), "javascript:alert(1)"),
        (("fuentes", 0, "fuente_url"), "https://usuario:clave@example.org/a"),
        (("fuentes", 0, "fuente_url"), "https://example.org/con espacios"),
    ],
)
def test_respuesta_incompatible_rechazada_por_schema(path, value):
    example = copy.deepcopy(EJEMPLOS[0][3])
    target = example
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    with pytest.raises(ValidationError):
        comprobar(example, {"$ref": "#/components/schemas/RespuestaDocumental"})


def test_abstencion_no_admite_contenido_y_ocupada_no_admite_fuentes():
    by_key = {(status, name): value for status, name, _, value in EJEMPLOS}
    abstention = copy.deepcopy(by_key[("200", "sin_evidencia")])
    source = by_key[("200", "respondida")]["fuentes"][0]
    abstention["fuentes"] = [source]
    busy = copy.deepcopy(by_key[("429", "sin_fuentes")])
    busy["fuentes"] = [source]
    for value, schema in [(abstention, "RespuestaDocumental"), (busy, "ErrorGeneracion429")]:
        with pytest.raises(ValidationError):
            comprobar(value, {"$ref": "#/components/schemas/" + schema})


def test_error_generacion_no_acepta_mensaje_crudo_ni_campos_de_respuesta():
    example = copy.deepcopy(next(value for status, _, _, value in EJEMPLOS if status == "503"))
    for key, value in [("mensaje", "error privado del proveedor"), ("afirmaciones", [])]:
        altered = {**example, key: value}
        with pytest.raises(ValidationError):
            comprobar(altered, {"$ref": "#/components/schemas/ErrorGeneracion503"})

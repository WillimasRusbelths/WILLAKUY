from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator, FormatChecker
from openapi_spec_validator import validate

RAIZ = Path(__file__).resolve().parents[3]
RUTA = RAIZ / "docs/api/administracion-documental.openapi.yaml"
PREFIJO = "/api/v1/admin"
VERSION = "a" * 64
INSTANTE = "2026-11-29T03:00:00Z"


@pytest.fixture(scope="module")
def contrato():
    return yaml.safe_load(RUTA.read_text(encoding="utf-8"))


def validador(contrato, esquema):
    return Draft202012Validator(
        {"components": contrato["components"], **esquema},
        format_checker=FormatChecker(),
    )


def esquema_respuesta(contrato, operacion, estado):
    respuesta = operacion["responses"][estado]
    if "$ref" in respuesta:
        respuesta = contrato["components"]["responses"][respuesta["$ref"].rsplit("/", 1)[-1]]
    return respuesta["content"]["application/json"]["schema"]


def test_openapi_administrativo_valido_y_autenticacion_por_operacion(contrato):
    validate(contrato)
    operaciones = {
        operacion["operationId"]: operacion
        for ruta in contrato["paths"].values()
        for operacion in ruta.values()
    }
    assert len(operaciones) == 23
    assert operaciones["emitirDesafio"]["security"] == []
    assert operaciones["leerPdfPublico"]["security"] == []
    assert operaciones["leerPdfPrivado"]["security"] == [{"sesion": []}]
    assert operaciones["iniciarSesionGoogle"]["security"] == [{"desafio": [], "csrf": []}]
    assert operaciones["reautenticar"]["security"] == [{"sesion": [], "desafio": [], "csrf": []}]
    for nombre in ("cargarDocumento", "editarPagina", "publicarDocumento", "revocarAdministrador"):
        assert operaciones[nombre]["security"] == [{"sesion": [], "csrf": []}]


@pytest.mark.parametrize(
    ("ruta", "metodo", "estado", "codigo"),
    [
        ("/sesion/google", "post", "401", "credencial_invalida"),
        ("/sesion/google", "post", "403", "acceso_denegado"),
        ("/sesion/desafio", "get", "403", "origen_invalido"),
        ("/administradores/{id}/revocacion", "post", "409", "ultimo_administrador"),
        ("/documentos", "post", "413", "pdf_demasiado_grande"),
        (
            "/documentos/{id}/versiones/{hash}/publicacion",
            "post",
            "422",
            "fecha_documento_requerida",
        ),
        ("/documentos/{id}/versiones/{hash}/intentos", "post", "429", "cuota_ocr"),
        ("/documentos/{id}/versiones/{hash}/intentos", "post", "503", "servicio_no_disponible"),
        ("/documentos/{id}/versiones/{hash}/intentos", "post", "504", "resultado_incierto"),
    ],
)
def test_errores_sinteticos_seguros(contrato, ruta, metodo, estado, codigo):
    operacion = contrato["paths"][PREFIJO + ruta][metodo]
    validar = validador(contrato, esquema_respuesta(contrato, operacion, estado))
    ejemplo = {"codigo": codigo, "id_solicitud": "solicitud-sintetica"}
    if estado == "504":
        assert not validar.is_valid(ejemplo)
        ejemplo["intento_id"] = "intento-sintetico"
    validar.validate(ejemplo)
    assert not validar.is_valid({**ejemplo, "credential": "valor-sintetico"})
    assert not validar.is_valid({**ejemplo, "codigo": "interno"})


def test_documento_fecha_civil_e_instantes_utc(contrato):
    operacion = contrato["paths"][PREFIJO + "/documentos/{id}"]["get"]
    validar = validador(contrato, esquema_respuesta(contrato, operacion, "200"))
    documento = {
        "id": "documento-sintetico",
        "publicacion_id": None,
        "titulo": "Documento sintético",
        "tipo": "comunicado",
        "ugel": None,
        "fecha_documento": "2026-11-27",
        "fuente_oficial_url": None,
        "estado_documento": "borrador",
        "estado_ocr": None,
        "revision": 1,
        "cargado_en": INSTANTE,
        "publicado_en": None,
        "versiones": [
            {
                "documento_id": "documento-sintetico",
                "version": VERSION,
                "tamano_bytes": 10485760,
                "paginas": 20,
                "revision": 1,
                "cargado_en": INSTANTE,
                "ultimo_intento": None,
            }
        ],
    }
    validar.validate(documento)
    validar.validate({**documento, "fecha_documento": None})
    assert not validar.is_valid({**documento, "fecha_documento": INSTANTE})
    assert not validar.is_valid({**documento, "cargado_en": "2026-11-28T22:00:00-05:00"})
    assert not validar.is_valid(
        {**documento, "versiones": [{**documento["versiones"][0], "paginas": 21}]}
    )


def test_publicacion_exige_confirmacion_y_paginas_validas(contrato):
    operacion = contrato["paths"][PREFIJO + "/documentos/{id}/versiones/{hash}/publicacion"]["post"]
    esquema = operacion["requestBody"]["content"]["application/json"]["schema"]
    validar = validador(contrato, esquema)
    publicacion = {
        "confirmar": True,
        "paginas_aprobadas": [1, 2],
        "paginas_excluidas": [3],
        "relaciones": ["ficha-sintetica"],
    }
    validar.validate(publicacion)
    assert not validar.is_valid({**publicacion, "confirmar": False})
    assert not validar.is_valid({**publicacion, "paginas_aprobadas": []})
    assert not validar.is_valid({**publicacion, "paginas_aprobadas": [1, 1]})
    assert not validar.is_valid({**publicacion, "paginas_excluidas": [21]})

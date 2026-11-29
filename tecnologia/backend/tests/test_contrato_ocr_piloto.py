"""Ejemplos sintéticos del intercambio interno de páginas OCR."""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, ValidationError

RUTA = Path(__file__).resolve().parents[3] / "docs/api/piloto-nube-ocr.schema.json"
ESQUEMA = json.loads(RUTA.read_text(encoding="utf-8"))
VALIDADOR = Draft202012Validator(ESQUEMA)


def test_salida_ocr_con_pagina_sin_texto_intermedia():
    Draft202012Validator.check_schema(ESQUEMA)
    VALIDADOR.validate(
        [
            {"pagina": 1, "texto": "Resolución sintética DEMO-001", "requiere_revision": False},
            {"pagina": 2, "texto": "", "requiere_revision": True},
            {"pagina": 3, "texto": "Fecha por confirmar", "requiere_revision": True},
        ]
    )


@pytest.mark.parametrize(
    "pagina",
    [
        {"pagina": 0, "texto": "Ejemplo", "requiere_revision": False},
        {"pagina": "1", "texto": "Ejemplo", "requiere_revision": False},
        {"pagina": 1, "texto": "", "requiere_revision": False},
        {"pagina": 1, "texto": " \n", "requiere_revision": True},
        {"pagina": 1, "texto": "Ejemplo"},
        {"pagina": 1, "texto": "Ejemplo", "requiere_revision": False, "metadatos": {}},
    ],
)
def test_rechaza_pagina_ocr_fuera_de_contrato(pagina):
    with pytest.raises(ValidationError):
        VALIDADOR.validate([pagina])


def test_rechaza_una_extraccion_sin_paginas():
    with pytest.raises(ValidationError):
        VALIDADOR.validate([])

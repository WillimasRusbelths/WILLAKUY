import json
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator, FormatChecker

from willakuy_backend.api import create_app
from willakuy_backend.config import Settings

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "tecnologia/rag/tests/fixtures"


@pytest.fixture
def contrato():
    return yaml.safe_load((ROOT / "docs/api/openapi.yaml").read_text(encoding="utf-8"))


@pytest.fixture
def assert_schema(contrato):
    def comprobar(respuesta, nombre):
        schema = {
            "$ref": f"#/components/schemas/{nombre}",
            "components": contrato["components"],
        }
        Draft202012Validator(schema, format_checker=FormatChecker()).validate(respuesta)

    return comprobar


@pytest.fixture
def datos():
    return json.loads((FIXTURES / "api.json").read_text(encoding="utf-8"))


@pytest.fixture
def app():
    # Direccion local inaccesible a proposito. Ninguna prueba unitaria requiere DB.
    return create_app(Settings("postgresql+psycopg://demo:secreto-test@127.0.0.1:1/test"))


@pytest.fixture
def client(app):
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client

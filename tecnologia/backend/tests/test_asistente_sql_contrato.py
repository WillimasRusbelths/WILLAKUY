import json
from pathlib import Path
from uuid import uuid4

import pytest
from pydantic import ValidationError
from willakuy_backend.asistente_sql_schemas import (
    RESULTADO,
    SOLICITUD,
    DetalleError,
    ErrorConsulta,
    ExitoCatalogos,
    ExitoListado,
)
from willakuy_backend.config import AsistenteSqlSettings, Settings
from willakuy_backend.schemas import Catalogos, ListadoPlazas


@pytest.mark.parametrize("operacion", ["catalogos", "listar", "detalle"])
def test_solicitudes_permitidas(operacion):
    datos = {"operacion": operacion}
    if operacion == "detalle":
        datos["id"] = "demo-001"
    assert SOLICITUD.validate_python(datos).operacion == operacion


@pytest.mark.parametrize(
    "campo", ["sql", "tabla", "fecha", "estado", "orden", "timeout", "habilitado", "datos"]
)
def test_no_admite_parametros_del_modelo(campo):
    with pytest.raises(ValidationError):
        SOLICITUD.validate_python({"operacion": "listar", campo: "dato-no-permitido"})


@pytest.mark.parametrize("pagina", [True, False, "1", 1.0, 0, -1, 1001, None])
def test_pagina_estricta(pagina):
    with pytest.raises(ValidationError):
        SOLICITUD.validate_python({"operacion": "listar", "pagina": pagina})


@pytest.mark.parametrize("pagina", [1, 1000])
def test_limites_pagina(pagina):
    assert SOLICITUD.validate_python({"operacion": "listar", "pagina": pagina}).pagina == pagina


@pytest.mark.parametrize("ugel", [None, "", "A" * 200, "' OR 1=1 --"])
def test_ugel_literal(ugel):
    assert SOLICITUD.validate_python({"operacion": "listar", "ugel": ugel}).ugel == ugel


@pytest.mark.parametrize("ugel", [1, True, [], "A" * 201])
def test_ugel_invalida(ugel):
    with pytest.raises(ValidationError):
        SOLICITUD.validate_python({"operacion": "listar", "ugel": ugel})


@pytest.mark.parametrize("identificador", ["", "A" * 201, 1, True, None])
def test_id_invalido(identificador):
    with pytest.raises(ValidationError):
        SOLICITUD.validate_python({"operacion": "detalle", "id": identificador})


def test_identificador_limite_y_operacion_cerrada():
    assert SOLICITUD.validate_python({"operacion": "detalle", "id": "A" * 200}).id == "A" * 200
    for datos in [{}, {"operacion": "borrar"}, {"operacion": "detalle"}, "SELECT 1", None, []]:
        with pytest.raises(ValidationError):
            SOLICITUD.validate_python(datos)


def test_resultados_excluyentes_y_tipados():
    exito = ExitoListado(id_solicitud=uuid4(), datos=ListadoPlazas(total=0, pagina=1, plazas=[]))
    error = ErrorConsulta(
        id_solicitud=uuid4(), error=DetalleError(codigo="NO_ENCONTRADO", mensaje="No encontrado.")
    )
    for resultado in [
        exito,
        error,
        ExitoCatalogos(id_solicitud=uuid4(), datos=Catalogos(ugels=[])),
    ]:
        assert RESULTADO.validate_json(resultado.model_dump_json()) == resultado
    for incorrecto in [
        exito.model_dump() | {"error": error.error.model_dump()},
        error.model_dump() | {"datos": {}},
        exito.model_dump() | {"datos": {"ugels": []}},
        error.model_dump() | {"error": {"codigo": "OTRO", "mensaje": "error"}},
    ]:
        with pytest.raises(ValidationError):
            RESULTADO.validate_python(incorrecto)


def test_ejemplos_documentados_validan():
    doc = Path(__file__).resolve().parents[3] / "docs/api/asistente-sql-interface.md"
    bloques = doc.read_text(encoding="utf-8").split("```json\n")[1:]
    assert len(bloques) == 5
    for bloque in bloques:
        texto = bloque.split("```", 1)[0]
        valor = json.loads(texto)
        (SOLICITUD if "ok" not in valor else RESULTADO).validate_json(texto)


def test_configuracion_por_defecto(monkeypatch):
    monkeypatch.delenv("ASISTENTE_SQL_HABILITADO", raising=False)
    monkeypatch.delenv("ASISTENTE_SQL_STATEMENT_TIMEOUT_MS", raising=False)
    assert AsistenteSqlSettings.from_env() == AsistenteSqlSettings(False, 3000)


@pytest.mark.parametrize("habilitado,timeout", [("true", "100"), ("false", "10000")])
def test_configuracion_valida(monkeypatch, habilitado, timeout):
    monkeypatch.setenv("ASISTENTE_SQL_HABILITADO", habilitado)
    monkeypatch.setenv("ASISTENTE_SQL_STATEMENT_TIMEOUT_MS", timeout)
    assert AsistenteSqlSettings.from_env() == AsistenteSqlSettings(
        habilitado == "true", int(timeout)
    )


@pytest.mark.parametrize(
    "variable,valor",
    [
        ("ASISTENTE_SQL_HABILITADO", "TRUE"),
        ("ASISTENTE_SQL_HABILITADO", "1"),
        ("ASISTENTE_SQL_HABILITADO", ""),
        ("ASISTENTE_SQL_HABILITADO", "secreto-demo"),
        ("ASISTENTE_SQL_STATEMENT_TIMEOUT_MS", "99"),
        ("ASISTENTE_SQL_STATEMENT_TIMEOUT_MS", "10001"),
        ("ASISTENTE_SQL_STATEMENT_TIMEOUT_MS", ""),
        ("ASISTENTE_SQL_STATEMENT_TIMEOUT_MS", "1.0"),
        ("ASISTENTE_SQL_STATEMENT_TIMEOUT_MS", "secreto-demo"),
    ],
)
def test_configuracion_invalida_no_filtra(monkeypatch, variable, valor):
    monkeypatch.setenv(variable, valor)
    with pytest.raises(ValueError) as exc:
        AsistenteSqlSettings.from_env()
    assert "secreto-demo" not in str(exc.value)


@pytest.mark.parametrize(
    "habilitado,timeout", [(1, 3000), (False, True), (True, 100.0), (True, "100"), (True, 99)]
)
def test_constructor_no_elude_validacion(habilitado, timeout):
    with pytest.raises(ValueError):
        AsistenteSqlSettings(habilitado, timeout)


def test_settings_http_ignora_variables_internas(monkeypatch, client):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://demo@127.0.0.1:1/test")
    esperado = Settings.from_env()
    monkeypatch.setenv("ASISTENTE_SQL_HABILITADO", "configuracion-invalida")
    monkeypatch.setenv("ASISTENTE_SQL_STATEMENT_TIMEOUT_MS", "configuracion-invalida")
    assert Settings.from_env() == esperado
    assert client.get("/api/v1/salud").status_code == 503

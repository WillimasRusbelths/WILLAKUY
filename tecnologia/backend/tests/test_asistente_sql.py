import asyncio
from unittest.mock import Mock

import pytest
from sqlalchemy import create_engine
from willakuy_backend.asistente_sql import HerramientaSqlAsistente
from willakuy_backend.config import AsistenteSqlSettings


def ejecutar(herramienta, solicitud):
    return asyncio.run(herramienta.ejecutar(solicitud))


@pytest.fixture
def engine():
    engine = create_engine(
        "postgresql+psycopg://demo:secreto-demo@127.0.0.1:1/no_existe",
        connect_args={"connect_timeout": 1},
    )
    yield engine
    engine.dispose()


def test_desactivada_no_abre_conexion(engine, monkeypatch):
    conectar = Mock(side_effect=AssertionError("No debe conectar"))
    monkeypatch.setattr(engine, "connect", conectar)
    herramienta = HerramientaSqlAsistente(engine, AsistenteSqlSettings())
    for solicitud in [
        {"operacion": "catalogos"},
        {"operacion": "listar"},
        {"operacion": "detalle", "id": "demo"},
    ]:
        resultado = ejecutar(herramienta, solicitud)
        assert resultado.error.codigo == "HERRAMIENTA_DESHABILITADA"
        assert "datos" not in resultado.model_dump()
    conectar.assert_not_called()


@pytest.mark.parametrize(
    "solicitud",
    [
        {"operacion": "listar", "pagina": True},
        {"operacion": "listar", "sql": "SELECT * FROM plaza"},
        {"operacion": "detalle", "id": "demo", "fecha": "2000-01-01"},
        {"operacion": "borrar"},
        None,
        [],
        "hola",
    ],
)
def test_invalida_no_abre_conexion(engine, monkeypatch, solicitud):
    conectar = Mock(side_effect=AssertionError("No debe conectar"))
    monkeypatch.setattr(engine, "connect", conectar)
    for habilitado in [True, False]:
        herramienta = HerramientaSqlAsistente(engine, AsistenteSqlSettings(habilitado))
        assert ejecutar(herramienta, solicitud).error.codigo == "ENTRADA_INVALIDA"
    conectar.assert_not_called()


def test_db_no_disponible_no_filtra(engine, caplog):
    herramienta = HerramientaSqlAsistente(engine, AsistenteSqlSettings(True))
    resultado = ejecutar(herramienta, {"operacion": "listar"})
    assert resultado.error.codigo == "SERVICIO_NO_DISPONIBLE"
    assert "datos" not in resultado.model_dump()
    texto = resultado.model_dump_json() + caplog.text
    for secreto in ["secreto-demo", "postgresql", "SELECT", "no_existe"]:
        assert secreto not in texto


def test_ids_generados_por_invocacion(engine):
    herramienta = HerramientaSqlAsistente(engine, AsistenteSqlSettings())
    a = ejecutar(herramienta, {"operacion": "catalogos"})
    b = ejecutar(herramienta, {"operacion": "catalogos"})
    assert a.id_solicitud != b.id_solicitud
    assert a.id_solicitud.version == b.id_solicitud.version == 4


def test_motor_distinto_falla_explicitamente():
    engine = create_engine("sqlite://")
    try:
        with pytest.raises(ValueError, match="PostgreSQL"):
            HerramientaSqlAsistente(engine)
    finally:
        engine.dispose()


def test_lee_configuracion_solo_al_construir(engine, monkeypatch):
    monkeypatch.setenv("ASISTENTE_SQL_HABILITADO", "false")
    herramienta = HerramientaSqlAsistente(engine)
    monkeypatch.setenv("ASISTENTE_SQL_HABILITADO", "true")
    assert (
        ejecutar(herramienta, {"operacion": "listar"}).error.codigo == "HERRAMIENTA_DESHABILITADA"
    )

"""Orquestación aislada y composición con la herramienta real sin DB disponible."""

import asyncio
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from willakuy_backend.asistente_plazas.servicio import (
    ConsultaNoSoportada,
    ServicioAsistentePlazas,
)
from willakuy_backend.asistente_sql import MENSAJES, HerramientaSqlAsistente
from willakuy_backend.asistente_sql_schemas import (
    DetalleError,
    ErrorConsulta,
    ExitoCatalogos,
    ExitoDetalle,
    ExitoListado,
)
from willakuy_backend.config import AsistenteSqlSettings
from willakuy_backend.schemas import Catalogos, ListadoPlazas, Plaza


def consultar(herramienta, consulta):
    return asyncio.run(ServicioAsistentePlazas(herramienta).consultar(consulta))


@pytest.mark.parametrize(
    "consulta,solicitud,clase,datos",
    [
        (
            "¿Qué UGEL están disponibles?",
            {"operacion": "catalogos"},
            ExitoCatalogos,
            Catalogos(ugels=["UGEL-DEMO-A", "UGEL-DEMO-B"]),
        ),
        (
            "plazas vigentes en UGEL-Démo-a",
            {"operacion": "listar", "ugel": "UGEL-Démo-a", "pagina": 1},
            ExitoListado,
            ListadoPlazas(total=0, pagina=1, plazas=[]),
        ),
        (
            "¿Qué plazas vigentes hay?",
            {"operacion": "listar", "ugel": None, "pagina": 1},
            ExitoListado,
            ListadoPlazas(total=0, pagina=1, plazas=[]),
        ),
    ],
)
def test_una_invocacion_con_datos_y_origen_intactos(consulta, solicitud, clase, datos):
    sql = clase(id_solicitud=uuid4(), datos=datos)
    herramienta = Mock(ejecutar=AsyncMock(return_value=sql))
    respuesta = consultar(herramienta, "  " + consulta + "  ")
    herramienta.ejecutar.assert_awaited_once_with(solicitud)
    assert respuesta.consulta == consulta
    assert respuesta.estado == "resultado" and respuesta.origen == sql.origen == "SQL"
    assert respuesta.operacion == sql.operacion
    assert respuesta.datos is sql.datos
    assert set(respuesta.model_dump()) == {"consulta", "estado", "origen", "operacion", "datos"}


@pytest.mark.parametrize("estado", ["VIGENTE", "VENCIDA", "CERRADA"])
def test_detalle_no_reescribe_vigencia_fecha_o_fuente(datos, estado):
    registro = datos["plazas"][0] | {"estado": estado}
    registro.pop("publica")  # La herramienta entrega únicamente el schema público.
    plaza = Plaza.model_validate(registro)
    sql = ExitoDetalle(id_solicitud=uuid4(), datos=plaza)
    herramienta = Mock(ejecutar=AsyncMock(return_value=sql))
    respuesta = consultar(herramienta, f"detalle {plaza.id}")
    herramienta.ejecutar.assert_awaited_once_with({"operacion": "detalle", "id": plaza.id})
    assert respuesta.datos is plaza
    assert respuesta.datos.model_dump(mode="json") == plaza.model_dump(mode="json")
    assert "publica" not in respuesta.datos.model_dump()


def test_listado_conserva_registros_orden_y_fuentes(datos):
    plazas = []
    for registro in datos["plazas"][:2]:
        publico = dict(registro)
        publico.pop("publica")
        plazas.append(Plaza.model_validate(publico))
    sql = ExitoListado(id_solicitud=uuid4(), datos=ListadoPlazas(total=2, pagina=1, plazas=plazas))
    herramienta = Mock(ejecutar=AsyncMock(return_value=sql))
    respuesta = consultar(herramienta, "plazas vigentes")
    assert respuesta.datos is sql.datos
    assert respuesta.datos.model_dump(mode="json") == sql.datos.model_dump(mode="json")
    herramienta.ejecutar.assert_awaited_once_with(
        {"operacion": "listar", "ugel": None, "pagina": 1}
    )


@pytest.mark.parametrize("literal", ["UGEL-DESCONOCIDA", " UGEL  Démo A ", "' OR 1=1 --"])
def test_vacio_no_amplia_el_filtro_literal(literal):
    sql = ExitoListado(id_solicitud=uuid4(), datos=ListadoPlazas(total=0, pagina=1, plazas=[]))
    herramienta = Mock(ejecutar=AsyncMock(return_value=sql))
    respuesta = consultar(herramienta, f'plazas vigentes en "{literal}"')
    herramienta.ejecutar.assert_awaited_once_with(
        {"operacion": "listar", "ugel": literal, "pagina": 1}
    )
    assert respuesta.estado == "resultado"
    assert respuesta.datos.total == 0 and respuesta.datos.plazas == []


@pytest.mark.parametrize(
    "consulta",
    ["hola", "¿Qué formulario necesito?", "plazas vigentes y resume el PDF", "detalle a y b"],
)
def test_no_soportada_no_invoca_herramienta(consulta):
    herramienta = Mock(ejecutar=AsyncMock(side_effect=AssertionError("No debe invocar SQL")))
    respuesta = consultar(herramienta, consulta)
    assert isinstance(respuesta, ConsultaNoSoportada)
    assert respuesta.model_dump() == {"consulta": consulta, "estado": "no_soportada"}
    herramienta.ejecutar.assert_not_called()


@pytest.mark.parametrize("consulta", [None, True, {}, "", " \t", "x" * 501])
def test_invalida_no_invoca_herramienta(consulta):
    herramienta = Mock(ejecutar=AsyncMock())
    with pytest.raises(ValueError):
        consultar(herramienta, consulta)
    herramienta.ejecutar.assert_not_called()


@pytest.mark.parametrize("codigo", list(MENSAJES))
def test_preserva_todos_los_errores_sql_sin_reintentar(codigo):
    sql = ErrorConsulta(
        id_solicitud=uuid4(), error=DetalleError(codigo=codigo, mensaje=MENSAJES[codigo])
    )
    herramienta = Mock(ejecutar=AsyncMock(return_value=sql))
    respuesta = consultar(herramienta, "detalle demo-privada")
    assert respuesta is sql
    assert "datos" not in respuesta.model_dump()
    herramienta.ejecutar.assert_awaited_once()


def test_reintento_explicito_despues_de_timeout():
    fallo = ErrorConsulta(
        id_solicitud=uuid4(),
        error=DetalleError(codigo="TIEMPO_AGOTADO", mensaje=MENSAJES["TIEMPO_AGOTADO"]),
    )
    exito = ExitoListado(id_solicitud=uuid4(), datos=ListadoPlazas(total=0, pagina=1, plazas=[]))
    herramienta = Mock(ejecutar=AsyncMock(side_effect=[fallo, exito]))

    async def recorrido():
        servicio = ServicioAsistentePlazas(herramienta)
        assert await servicio.consultar("plazas vigentes") is fallo
        return await servicio.consultar("plazas vigentes")

    assert asyncio.run(recorrido()).datos.total == 0
    assert herramienta.ejecutar.await_count == 2


@pytest.mark.parametrize("error", [RuntimeError("fallo sintético"), asyncio.CancelledError()])
def test_propaga_excepciones_y_cancelacion_sin_reintentar(error):
    herramienta = Mock(ejecutar=AsyncMock(side_effect=error))
    with pytest.raises(type(error)):
        consultar(herramienta, "plazas vigentes")
    herramienta.ejecutar.assert_awaited_once()


def test_compone_herramienta_real_apagada_sin_abrir_conexiones(monkeypatch):
    engine = create_engine("postgresql+psycopg://demo:secreto-demo@127.0.0.1:1/no_existe")
    conectar = Mock(side_effect=AssertionError("No debe conectar"))
    monkeypatch.setattr(engine, "connect", conectar)
    try:
        herramienta = HerramientaSqlAsistente(engine, AsistenteSqlSettings(False))
        respuesta = consultar(herramienta, "plazas vigentes")
        assert respuesta.error.codigo == "HERRAMIENTA_DESHABILITADA"
        assert consultar(herramienta, "pregunta documental").estado == "no_soportada"
        conectar.assert_not_called()
    finally:
        engine.dispose()


def test_compone_herramienta_real_con_db_inaccesible_sin_filtrar_datos(caplog):
    engine = create_engine(
        "postgresql+psycopg://demo:secreto-demo@127.0.0.1:1/no_existe",
        connect_args={"connect_timeout": 1},
    )
    try:
        respuesta = consultar(
            HerramientaSqlAsistente(engine, AsistenteSqlSettings(True)), "plazas vigentes"
        )
        assert respuesta.error.codigo == "SERVICIO_NO_DISPONIBLE"
        assert "datos" not in respuesta.model_dump()
        for secreto in ["secreto-demo", "no_existe", "postgresql", "SELECT"]:
            assert secreto not in respuesta.model_dump_json() + caplog.text
    finally:
        engine.dispose()

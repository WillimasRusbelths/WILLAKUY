"""Adaptador a la frontera del backend (J1/J2) con dobles solo de tests.

Verifica la forma `responder(consulta, fuentes) -> dict`, el mapeo hacia 503/504, el cierre
y la fábrica sin argumentos. No prueban el backend, un proveedor real ni respaldo semántico.
"""

import asyncio
import copy
import hashlib

import pytest
from willakuy_rag.llm.ollama import MODELO_S3
from willakuy_rag.respuestas.adaptador import ServicioGeneracion
from willakuy_rag.respuestas.errores import GeneracionAgotada, GeneracionError, MotivoGeneracion
from willakuy_rag.respuestas.fabrica import VARIABLES, crear_servicio_generacion
from willakuy_rag.respuestas.modelos import SalidaGenerador
from willakuy_rag.utils import RagUnavailableError

VERSION = hashlib.sha256(b"doc sintetico").hexdigest()
CLAVE_SINTETICA = "clave-sintetica-secreta"


def fuente(cita_id="F1", texto="Pasaje sintético completo.", pagina=1):
    """Fuente ya numerada por el backend (siete claves de FuenteRespuesta). Solo tests."""
    return {
        "cita_id": cita_id,
        "documento_id": "doc-demo-001",
        "titulo": "Convocatoria sintética de prueba",
        "version": VERSION,
        "pagina": pagina,
        "texto": texto,
        "fuente_url": "https://example.org/fixtures/convocatoria-sintetica.pdf",
    }


class GeneradorFalso:
    """Doble solo en tests."""

    def __init__(self, propuesta=None, *, error=None):
        self.propuesta, self.error, self.mensajes, self.cerrado = propuesta, error, [], 0

    async def generar(self, mensajes):
        self.mensajes.append(mensajes)
        if self.error:
            raise self.error
        return SalidaGenerador(self.propuesta, {"model": "doble"})

    async def aclose(self):
        self.cerrado += 1


def propuesta(*citas):
    return {"sin_evidencia": False, "afirmaciones": [{"texto": "Dato.", "citas": list(citas)}]}


def ejecutar(coro):
    return asyncio.run(coro)


def test_respondida_devuelve_dict_con_solo_las_fuentes_citadas():
    generador = GeneradorFalso(propuesta("F2"))
    servicio = ServicioGeneracion(generador)
    fuentes = [fuente("F1", "uno"), fuente("F2", "dos", 2)]
    copia = copy.deepcopy(fuentes)
    salida = ejecutar(servicio.responder("requisitos", fuentes))
    assert set(salida) == {"consulta", "estado", "afirmaciones", "fuentes"}
    assert salida["consulta"] == "requisitos" and salida["estado"] == "respondida"
    assert salida["afirmaciones"] == [{"texto": "Dato.", "citas": ["F2"]}]
    assert salida["fuentes"] == [fuente("F2", "dos", 2)]  # copiada del mapa del servidor
    assert fuentes == copia  # la entrada del backend no se modifica
    assert len(generador.mensajes) == 1


def test_abstencion_valida_es_200_sin_fuentes_ni_error():
    servicio = ServicioGeneracion(GeneradorFalso({"sin_evidencia": True, "afirmaciones": []}))
    salida = ejecutar(servicio.responder("correo", [fuente()]))
    assert salida == {
        "consulta": "correo",
        "estado": "sin_evidencia",
        "afirmaciones": [],
        "fuentes": [],
    }


def test_sin_fuentes_no_invoca_al_proveedor():
    generador = GeneradorFalso(propuesta("F1"))
    salida = ejecutar(ServicioGeneracion(generador).responder("x", []))
    assert salida["estado"] == "sin_evidencia" and generador.mensajes == []


def test_cita_a_fuente_no_suministrada_se_rechaza_como_503_con_fuentes():
    servicio = ServicioGeneracion(GeneradorFalso(propuesta("F3")))
    with pytest.raises(GeneracionError) as info:
        ejecutar(servicio.responder("x", [fuente()]))
    assert not isinstance(info.value, TimeoutError)
    assert info.value.motivo is MotivoGeneracion.PROPUESTA_INVALIDA
    assert [f.cita_id for f in info.value.fuentes] == ["F1"]


def test_agotado_es_timeout_para_que_el_backend_responda_504():
    servicio = ServicioGeneracion(GeneradorFalso(error=GeneracionError(MotivoGeneracion.AGOTADO)))
    with pytest.raises(GeneracionAgotada) as info:
        ejecutar(servicio.responder("x", [fuente()]))
    assert isinstance(info.value, TimeoutError) and isinstance(info.value, GeneracionError)
    assert [f.cita_id for f in info.value.fuentes] == ["F1"]
    assert str(info.value) == "No se pudo generar la respuesta."


@pytest.mark.parametrize(
    "motivo",
    [
        MotivoGeneracion.PROVEEDOR_LIMITADO,
        MotivoGeneracion.NO_CONFIGURADO,
        MotivoGeneracion.CONEXION,
        MotivoGeneracion.RESPUESTA_INVALIDA,
    ],
)
def test_otros_fallos_son_503_no_timeout(motivo):
    servicio = ServicioGeneracion(GeneradorFalso(error=GeneracionError(motivo)))
    with pytest.raises(GeneracionError) as info:
        ejecutar(servicio.responder("x", [fuente()]))
    assert not isinstance(info.value, TimeoutError) and info.value.motivo is motivo


def test_contexto_que_no_cabe_no_llama_al_proveedor():
    generador = GeneradorFalso(propuesta("F1"))
    with pytest.raises(GeneracionError) as info:
        ejecutar(ServicioGeneracion(generador).responder("x", [fuente(texto="a" * 7000)]))
    assert info.value.motivo is MotivoGeneracion.CONTEXTO_EXCEDIDO and generador.mensajes == []


def _malformadas():
    sin_clave = fuente()
    del sin_clave["titulo"]
    return {
        "no_lista": "F1",
        "elemento_no_dict": ["F1"],
        "clave_extra": [{**fuente(), "puntuacion": 0.9}],
        "clave_faltante": [sin_clave],
        "id_inexistente": [fuente("F9")],
        "id_duplicado": [fuente("F1"), fuente("F1", "otro")],
        "version_no_sha": [{**fuente(), "version": "v1"}],
        "pagina_cero": [{**fuente(), "pagina": 0}],
        "pagina_bool": [{**fuente(), "pagina": True}],
        "url_no_http": [{**fuente(), "fuente_url": "file:///etc/passwd"}],
        "texto_vacio": [{**fuente(), "texto": "  "}],
        "mas_de_cinco": [fuente(f"F{i}", str(i)) for i in range(1, 6)] + [fuente("F1", "x")],
    }


@pytest.mark.parametrize("nombre", sorted(_malformadas()))
def test_fuentes_malformadas_del_backend_no_llegan_al_proveedor(nombre):
    generador = GeneradorFalso(propuesta("F1"))
    with pytest.raises(GeneracionError) as info:
        ejecutar(ServicioGeneracion(generador).responder("x", _malformadas()[nombre]))
    assert generador.mensajes == [] and info.value.fuentes == ()


@pytest.mark.parametrize("consulta", ["", "   ", "a" * 501, 5, None])
def test_consulta_invalida_no_llega_al_proveedor(consulta):
    generador = GeneradorFalso(propuesta("F1"))
    with pytest.raises(GeneracionError):
        ejecutar(ServicioGeneracion(generador).responder(consulta, [fuente()]))
    assert generador.mensajes == []


def test_cerrar_es_idempotente_libera_el_generador_y_bloquea_nuevas_llamadas():
    generador = GeneradorFalso(propuesta("F1"))
    servicio = ServicioGeneracion(generador)

    async def escenario():
        await servicio.cerrar()
        await servicio.cerrar()
        with pytest.raises(GeneracionError):
            await servicio.responder("x", [fuente()])

    ejecutar(escenario())
    assert generador.cerrado == 1 and generador.mensajes == []


def test_el_servicio_cumple_el_protocolo_del_backend():
    servicio = ServicioGeneracion(GeneradorFalso())
    assert asyncio.iscoroutinefunction(servicio.responder)
    assert asyncio.iscoroutinefunction(servicio.cerrar)


def test_fabrica_sin_configuracion_falla_sin_filtrar_valores():
    with pytest.raises(RagUnavailableError) as info:
        crear_servicio_generacion({"WILLAKUY_LLM_API_KEY": CLAVE_SINTETICA})
    mensaje = str(info.value)
    assert "WILLAKUY_LLM_BASE_URL" in mensaje and "WILLAKUY_LLM_MODEL" in mensaje
    assert CLAVE_SINTETICA not in mensaje


def test_fabrica_con_configuracion_devuelve_servicio_sin_exponer_la_clave():
    entorno = dict(
        zip(
            VARIABLES,
            ["http://127.0.0.1:11434", MODELO_S3],
            strict=True,
        )
    )
    servicio = crear_servicio_generacion(entorno)
    assert isinstance(servicio, ServicioGeneracion)
    assert CLAVE_SINTETICA not in repr(servicio) + repr(servicio._generador)
    ejecutar(servicio.cerrar())

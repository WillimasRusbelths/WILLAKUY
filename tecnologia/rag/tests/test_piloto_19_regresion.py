"""El oráculo rechaza los fallos observados en #94; no simula calidad del LLM."""

import copy

import pytest

from .evaluation_respuestas.piloto_19_regresion import evaluar


def respuesta(texto, documento="pn12-fe-erratas", pagina=1):
    return {
        "estado": "respondida",
        "afirmaciones": [{"texto": texto, "citas": ["F1"]}],
        "fuentes": [{"cita_id": "F1", "documento_id": documento, "pagina": pagina}],
    }


def test_rechaza_fecha_historica_y_respuesta_incompleta_observadas():
    assert not evaluar("vigente", respuesta("La adjudicación se realiza el 15 de enero de 2027."))
    assert not evaluar(
        "resolucion", respuesta("La resolución está presente en el documento.", "pn12-resolucion")
    )


def test_exige_contenido_y_fuente_en_la_misma_afirmacion():
    correcta = respuesta("La adjudicación se realiza el 18 de enero de 2027.")
    assert evaluar("vigente", correcta)
    incorrecta = copy.deepcopy(correcta)
    incorrecta["afirmaciones"][0]["citas"] = ["F9"]
    assert not evaluar("vigente", incorrecta)
    incorrecta = copy.deepcopy(correcta)
    incorrecta["fuentes"][0]["pagina"] = 2
    assert not evaluar("vigente", incorrecta)
    assert evaluar("resolucion", respuesta("Aprueba las bases.", "pn12-resolucion"))
    assert evaluar(
        "historica", respuesta("Antes figuraba el 15 de enero de 2027.", "pn12-cronograma", 2)
    )


@pytest.mark.parametrize("estado", ["error", "respondida"])
def test_error_o_fuentes_no_son_abstencion(estado):
    assert not evaluar("abstencion", {"estado": estado, "afirmaciones": [], "fuentes": []})
    assert evaluar("abstencion", {"estado": "sin_evidencia", "afirmaciones": [], "fuentes": []})

import asyncio

import pytest

from tecnologia.rag.tests.evaluar_corpus_s5 import cargar_casos

from .restauracion import comparar_caso, evaluar_restauracion


@pytest.fixture
def hemeroteca():
    datos, _, documentos = cargar_casos()
    caso = next(caso for caso in datos["casos"] if caso["id"] == "S5-03")
    evidencia = caso["esperado"]
    doc = documentos[evidencia["archivo"]]
    fragmento = {
        "documento_id": doc.document_id,
        "version": doc.version,
        "pagina": evidencia["pagina"],
        "fuente_url": doc.source_url,
        "texto": evidencia["pasaje"],
    }
    return caso, documentos, fragmento


def test_conserva_procedencia_aunque_varie_la_posicion(hemeroteca):
    caso, documentos, fragmento = hemeroteca
    distractor = fragmento | {"pagina": 1, "texto": "Otro pasaje"}
    reporte = comparar_caso(caso, documentos, [fragmento, distractor], [distractor, fragmento])

    assert reporte["aprobado"] and reporte["misma_procedencia"]
    assert reporte["origen"]["posicion_esperada"] == 1
    assert reporte["restaurada"]["posicion_esperada"] == 2


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("documento_id", "otro-id"),
        ("version", "0" * 64),
        ("pagina", 9),
        ("fuente_url", "https://example.org/otra-fuente"),
        ("texto", "Otro pasaje"),
    ],
)
def test_detecta_evidencia_discrepante(hemeroteca, campo, valor):
    caso, documentos, fragmento = hemeroteca
    reporte = comparar_caso(caso, documentos, [fragmento], [fragmento | {campo: valor}])

    assert reporte["origen"]["aprobado"]
    assert not reporte["restaurada"]["aprobado"]
    assert not reporte["aprobado"]


@pytest.mark.parametrize("archivo", ["hemeroteca-v1.pdf", "hemeroteca-auxiliar.pdf"])
def test_rechaza_exclusion_aunque_ambas_bases_devuelvan_lo_mismo(hemeroteca, archivo):
    caso, documentos, fragmento = hemeroteca
    excluido = documentos[archivo]
    resultados = [
        fragmento,
        fragmento | {"documento_id": excluido.document_id, "version": excluido.version},
    ]
    reporte = comparar_caso(caso, documentos, resultados, resultados)

    assert reporte["misma_procedencia"]
    assert reporte["restaurada"]["top5"][1]["excluido"]
    assert reporte["origen"]["top5"][1]["excluido"]
    assert not reporte["aprobado"]


def test_detecta_un_fragmento_faltante_aunque_se_recupere_el_pasaje_esperado(hemeroteca):
    caso, documentos, fragmento = hemeroteca
    reporte = comparar_caso(caso, documentos, [fragmento, fragmento], [fragmento])

    assert reporte["origen"]["aprobado"] and reporte["restaurada"]["aprobado"]
    assert not reporte["misma_procedencia"]
    assert not reporte["aprobado"]


def test_rechaza_la_misma_base_con_diferente_usuario_o_esquema_url(tmp_path):
    with pytest.raises(ValueError, match="dos bases de prueba distintas"):
        asyncio.run(
            evaluar_restauracion(
                "postgresql://origen@localhost/prueba",
                "postgresql+psycopg://destino@localhost:5432/prueba",
                tmp_path / "modelo.json",
            )
        )

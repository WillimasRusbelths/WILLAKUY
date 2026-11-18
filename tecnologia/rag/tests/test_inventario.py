import json
import os
from pathlib import Path
from shutil import copytree

import psycopg
import pytest
from willakuy_rag import cli
from willakuy_rag.ingestion.inventario import cargar_inventario
from willakuy_rag.utils import PdfIngestionError, RagUnavailableError

FIXTURES = Path(__file__).parent / "fixtures" / "corpus-s5"
LOTE = FIXTURES / "inventario-completo.json"


def leer(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def inventario(tmp_path):
    copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    return tmp_path / LOTE.name


@pytest.mark.parametrize(
    ("cambios", "mensaje"),
    [
        ({"sha256": "0" * 64}, "no coincide"),
        ({"sha256": "a" * 63}, "64 caracteres"),
        ({"tipo": "institucional"}, "autorización"),
        ({"tipo": "institucional", "autorizacion": " "}, "autorización"),
        ({"tipo": "otro"}, "tipo"),
        ({"fuente_url": "https://usuario:clave@example.org"}, "fuente HTTP"),
        ({"fuente_url": "https://example.org:incorrecto"}, "Fuente HTTP"),
        ({"fuente_url": "https://example.org/fuente con espacios"}, "Fuente HTTP"),
        ({"documento_id": 1}, "texto"),
        ({"titulo": " "}, "texto"),
        ({"titulo": "Nombre\x00inválido"}, "texto"),
        ({"otro": "valor"}, "Campos"),
        ({"archivo": "no-existe.pdf"}, "PDF válido"),
    ],
)
def test_rechaza_filas_invalidas(inventario, cambios, mensaje):
    datos = leer(inventario)
    datos["documentos"][1].update(cambios)
    inventario.write_text(json.dumps(datos), encoding="utf-8")
    with pytest.raises(PdfIngestionError, match=f"Fila 2: .*{mensaje}"):
        cargar_inventario(inventario)


def test_rechaza_version_duplicada_y_acepta_referencia_institucional(inventario):
    datos = leer(inventario)
    datos["documentos"][0].update(tipo="institucional", autorizacion="REF-SINTETICA-DE-PRUEBA")
    inventario.write_text(json.dumps(datos), encoding="utf-8")
    assert len(cargar_inventario(inventario)) == 3
    datos["documentos"].append(datos["documentos"][0])
    inventario.write_text(json.dumps(datos), encoding="utf-8")
    with pytest.raises(PdfIngestionError, match="Fila 4: .*duplicado"):
        cargar_inventario(inventario)


def test_cli_validacion_local_y_rechazo_antes_de_abrir_el_retriever(
    inventario, capsys, monkeypatch
):
    def no_crear():
        pytest.fail("La validación local no debe inicializar el servicio.")

    monkeypatch.setattr(cli, "crear_retriever", no_crear)
    assert cli.main(["validar-inventario", str(inventario)]) == 0
    assert [doc["documento_id"] for doc in json.loads(capsys.readouterr().out)["documentos"]] == [
        "s5-hemeroteca",
        "s5-huerto",
        "s5-hemeroteca",
    ]
    (inventario.parent / "hemeroteca-v2.pdf").write_bytes(b"archivo no PDF")
    assert cli.main(["ingerir-inventario", str(inventario)]) == 2
    assert "Fila 3" in json.loads(capsys.readouterr().out)["mensaje"]


def test_cli_fallo_parcial_reporta_pendientes_en_orden(capsys, monkeypatch):
    documentos = cargar_inventario(LOTE)

    class RetrieverControlado:
        def ingest_document(self, doc):
            if doc != documentos[0]:
                raise RagUnavailableError("detalle interno SINTETICO")
            return {"documento_id": doc.document_id, "version": doc.version, "estado": "indexado"}

    monkeypatch.setattr(cli, "crear_retriever", RetrieverControlado)
    assert cli.main(["ingerir-inventario", str(LOTE)]) == 3
    out = capsys.readouterr().out
    assert "detalle interno" not in out
    resultado = json.loads(out)
    assert resultado["codigo"] == "SERVICIO_NO_DISPONIBLE"
    assert [doc["version"] for doc in resultado["procesados"]] == [documentos[0].version]
    assert [doc["version"] for doc in resultado["pendientes"]] == [
        doc.version for doc in documentos[1:]
    ]


def test_pasajes_y_paginas_de_los_casos_coinciden_con_los_pdf():
    archivos = {}
    for nombre in ("base", "revision", "auxiliar"):
        path = FIXTURES / f"inventario-{nombre}.json"
        for fila, doc in zip(leer(path)["documentos"], cargar_inventario(path), strict=True):
            archivos[fila["archivo"]] = doc
    casos = leer(FIXTURES / "casos.json")["casos"]
    assert len({caso["id"] for caso in casos}) == len(casos)
    for caso in casos:
        esperado = caso["esperado"]
        doc = archivos[esperado["archivo"]]
        assert esperado["pasaje"] in doc.pages[esperado["pagina"] - 1].text
        assert esperado["archivo"] not in caso["excluir_archivos"]
        assert set(caso["excluir_archivos"]) <= archivos.keys()
        for distractor in caso["distractores"]:
            pagina = archivos[distractor["archivo"]].pages[distractor["pagina"] - 1]
            assert esperado["pasaje"] not in pagina.text


@pytest.mark.postgres
@pytest.mark.real_model
def test_cli_lote_repetido_conserva_versiones_con_postgres_y_e5(postgres_url, monkeypatch, capsys):
    monkeypatch.setenv("DATABASE_URL", postgres_url)
    monkeypatch.setenv("RAG_CORPUS", "s5-principal")
    monkeypatch.setenv("RAG_MODEL_MANIFEST", os.environ["RAG_TEST_MODEL_MANIFEST"])
    documentos = cargar_inventario(LOTE)
    for estado in ("indexado", "existente"):
        assert cli.main(["ingerir-inventario", str(LOTE)]) == 0
        resultado = json.loads(capsys.readouterr().out.splitlines()[-1])
        assert resultado["pendientes"] == []
        assert [doc["estado"] for doc in resultado["procesados"]] == [estado] * 3
        assert [doc["version"] for doc in resultado["procesados"]] == [
            doc.version for doc in documentos
        ]

    with psycopg.connect(postgres_url) as conn:
        filas = conn.execute(
            "SELECT documento_id, version, activo FROM rag_documento WHERE corpus = %s",
            ("s5-principal",),
        ).fetchall()
    assert set(filas) == {
        (doc.document_id, doc.version, activo)
        for doc, activo in zip(documentos, (False, True, True), strict=True)
    }

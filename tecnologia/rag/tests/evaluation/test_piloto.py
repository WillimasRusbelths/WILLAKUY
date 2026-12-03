import json
import os
from types import SimpleNamespace

import httpx
import pytest
from willakuy_rag.embeddings import MODEL_REVISION

from tecnologia.rag.tests.evaluar_corpus_s5 import cargar_casos
from tecnologia.rag.tests.test_model_artifacts import manifest_path  # noqa: F401

from .perfil_e5 import verificar_perfil
from .piloto import RUTA_BUSQUEDA, verificar_recuperacion


@pytest.fixture
def perfil(monkeypatch, manifest_path):  # noqa: F811
    data = json.loads(manifest_path.read_text())
    data["revision"] = MODEL_REVISION
    manifest_path.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("TRANSFORMERS_OFFLINE", "1")
    monkeypatch.setattr(os, "statvfs", lambda _: SimpleNamespace(f_flag=os.ST_RDONLY))
    return manifest_path


def test_perfil_verificado_offline_y_solo_lectura(perfil):
    resultado = verificar_perfil(perfil)
    assert resultado["apto"] and resultado["revision"] == MODEL_REVISION
    assert len(resultado["manifiesto_sha256"]) == 64


@pytest.mark.parametrize("problema", ["manifiesto", "revision", "montaje", "offline"])
def test_perfil_rechaza_configuracion_incorrecta(perfil, problema, monkeypatch):
    if problema == "manifiesto":
        perfil.write_text("manifiesto sintético inválido")
    elif problema == "revision":
        data = json.loads(perfil.read_text())
        data["revision"] = "1" * 40
        perfil.write_text(json.dumps(data))
    elif problema == "montaje":
        monkeypatch.setattr(os, "statvfs", lambda _: SimpleNamespace(f_flag=0))
    else:
        monkeypatch.delenv("HF_HUB_OFFLINE")
    resultado = verificar_perfil(perfil)
    assert not resultado["apto"]
    if problema == "manifiesto":
        assert resultado["diagnostico"] == "manifiesto_invalido"


@pytest.fixture
def respuesta_hemeroteca():
    datos, _, documentos = cargar_casos()
    caso = next(caso for caso in datos["casos"] if caso["id"] == "S5-03")
    esperado = caso["esperado"]
    doc = documentos[esperado["archivo"]]
    fragmento = {
        "documento_id": doc.document_id,
        "titulo": doc.title,
        "version": doc.version,
        "pagina": esperado["pagina"],
        "texto": esperado["pasaje"],
        "fuente_url": doc.source_url,
        "puntuacion": 0.8,
    }
    return {"consulta": caso["consulta"], "resultados": [fragmento]}, documentos


@pytest.mark.parametrize(
    "problema",
    [None, "http", "json", "consulta", "pagina", "fuente_url", "texto", "anterior", "auxiliar"],
)
def test_contraste_http_por_caso(respuesta_hemeroteca, problema):
    cuerpo, documentos = respuesta_hemeroteca
    consulta = cuerpo["consulta"]
    if problema == "consulta":
        cuerpo["consulta"] = "Otra consulta"
    elif problema in {"pagina", "fuente_url", "texto"}:
        cuerpo["resultados"][0][problema] = {
            "pagina": 1,
            "fuente_url": "https://example.org/otra-fuente",
            "texto": "Otro pasaje",
        }[problema]
    elif problema in {"anterior", "auxiliar"}:
        archivo = "hemeroteca-v1.pdf" if problema == "anterior" else "hemeroteca-auxiliar.pdf"
        doc = documentos[archivo]
        cuerpo["resultados"].append(
            cuerpo["resultados"][0]
            | {
                "documento_id": doc.document_id,
                "version": doc.version,
                "fuente_url": doc.source_url,
            }
        )

    def responder(request):
        assert request.method == "GET" and request.url.path == RUTA_BUSQUEDA
        assert dict(request.url.params) == {"q": consulta, "limite": "5"}
        if problema == "http":
            return httpx.Response(503, json={"codigo": "SERVICIO_NO_DISPONIBLE"})
        if problema == "json":
            return httpx.Response(200, text="Respuesta inválida")
        return httpx.Response(200, json=cuerpo)

    with httpx.Client(
        base_url="http://api.example.test", transport=httpx.MockTransport(responder)
    ) as client:
        reporte = verificar_recuperacion(client, ["S5-03"])

    caso = reporte["casos"][0]
    assert reporte["apto"] == caso["aprobado"] == (problema is None)
    assert caso["http"] == (503 if problema == "http" else 200)
    if problema in {"anterior", "auxiliar"}:
        assert caso["top5"][1]["excluido"]


@pytest.mark.parametrize("ids", [[], ["S5-01"], ["S5-05"], ["S5-03", "S5-03"]])
def test_rechaza_seleccion_fuera_del_corpus_y_fase_del_piloto(ids):
    with pytest.raises(ValueError, match="casos únicos"):
        verificar_recuperacion(None, ids)

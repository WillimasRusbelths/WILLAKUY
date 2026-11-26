import asyncio
import base64
import json
from io import BytesIO

import httpx
import pytest
from PIL import Image, ImageDraw
from pypdf import PdfReader
from willakuy_rag.ingestion.mistral_ocr import MODELO, URL, ErrorOcr, MistralOcr


@pytest.fixture
def escaneo():
    paginas = [Image.new("RGB", (800, 300), "white") for _ in range(2)]
    for numero, pagina in enumerate(paginas, 1):
        ImageDraw.Draw(pagina).text(
            (30, 40), f"CRONOGRAMA SINTETICO - PAGINA {numero}", fill="black"
        )
    archivo = BytesIO()
    paginas[0].save(archivo, format="PDF", save_all=True, append_images=paginas[1:])
    assert all(not pagina.extract_text() for pagina in PdfReader(archivo).pages)
    return archivo.getvalue()


def _pagina(indice, texto, confianza=0.96, **extra):
    return {
        "index": indice,
        "markdown": texto,
        "confidence_scores": {"minimum_page_confidence_score": confianza},
        **extra,
    }


def test_pdf_escaneado_envia_una_solicitud_y_conserva_paginas(escaneo):
    llamadas = []

    def responder(request):
        llamadas.append(request)
        assert str(request.url) == URL
        datos = json.loads(request.content)
        assert datos["model"] == MODELO and datos["confidence_scores_granularity"] == "page"
        prefijo, contenido = datos["document"]["document_url"].split(",", 1)
        assert prefijo == "data:application/pdf;base64" and base64.b64decode(contenido) == escaneo
        assert not datos["include_image_base64"]
        return httpx.Response(
            200,
            json={"pages": [_pagina(1, "Fecha por confirmar", 0.5), _pagina(0, "Plazo sintético")]},
        )

    cliente = MistralOcr("clave-sintetica", transporte=httpx.MockTransport(responder))
    assert asyncio.run(cliente.extraer_paginas(escaneo)) == [
        {"pagina": 1, "texto": "Plazo sintético", "requiere_revision": False},
        {"pagina": 2, "texto": "Fecha por confirmar", "requiere_revision": True},
    ]
    assert len(llamadas) == 1


def test_paginas_vacias_y_tablas_quedan_pendientes_de_revision(escaneo):
    respuesta = {
        "pages": [
            _pagina(0, "  \n"),
            _pagina(1, "Tabla sintética", tables=[{"id": "tabla-0"}]),
        ]
    }
    transporte = httpx.MockTransport(lambda _: httpx.Response(200, json=respuesta))
    paginas = asyncio.run(
        MistralOcr("clave-sintetica", transporte=transporte).extraer_paginas(escaneo)
    )
    assert [pagina["texto"] for pagina in paginas] == ["", "Tabla sintética"]
    assert all(pagina["requiere_revision"] for pagina in paginas)


@pytest.mark.parametrize("indices", [(0,), (0, 0), (0, 2), (False, 1)])
def test_rechaza_extraccion_parcial_o_indices_invalidos(escaneo, indices):
    respuesta = {"pages": [_pagina(indice, "Texto sintético") for indice in indices]}
    transporte = httpx.MockTransport(lambda _: httpx.Response(200, json=respuesta))
    with pytest.raises(ErrorOcr, match="respuesta_invalida"):
        asyncio.run(MistralOcr("clave-sintetica", transporte=transporte).extraer_paginas(escaneo))


@pytest.mark.parametrize(
    ("http", "codigo"),
    [
        (429, "cuota_agotada"),
        (503, "proveedor_no_disponible"),
        (302, "proveedor_no_disponible"),
        (504, "tiempo_agotado"),
        (200, "respuesta_invalida"),
    ],
)
def test_diagnostico_sin_cuerpo_ni_reintento(escaneo, http, codigo):
    llamadas = []

    def responder(request):
        llamadas.append(request)
        return httpx.Response(
            http, text="cuerpo privado", headers={"Location": "https://example.org"}
        )

    cliente = MistralOcr("clave-sintetica", transporte=httpx.MockTransport(responder))
    with pytest.raises(ErrorOcr) as error:
        asyncio.run(cliente.extraer_paginas(escaneo))
    assert str(error.value) == error.value.codigo == codigo
    assert len(llamadas) == 1


def test_timeout_total_y_pdf_invalido(escaneo):
    llamadas = []

    async def responder(request):
        llamadas.append(request)
        await asyncio.sleep(1)
        return httpx.Response(200)

    cliente = MistralOcr(
        "clave-sintetica", plazo_total=0.03, transporte=httpx.MockTransport(responder)
    )
    with pytest.raises(ErrorOcr, match="respuesta_invalida"):
        asyncio.run(cliente.extraer_paginas(b"archivo invalido"))
    assert not llamadas
    with pytest.raises(ErrorOcr, match="tiempo_agotado"):
        asyncio.run(cliente.extraer_paginas(escaneo))
    assert len(llamadas) == 1

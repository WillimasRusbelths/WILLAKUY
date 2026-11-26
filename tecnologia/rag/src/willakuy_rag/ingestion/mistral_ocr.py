"""Adaptador OCR del piloto para PDF autorizados y acotados por la ingesta."""

import asyncio
import base64
import json
import re
from io import BytesIO
from typing import Literal, TypedDict

import httpx
from pypdf import PdfReader

MODELO = "mistral-ocr-2512"
URL = "https://api.mistral.ai/v1/ocr"
MAX_PDF_BYTES = 10 * 1024 * 1024
MAX_RESPUESTA_BYTES = 2 * 1024 * 1024
MAX_PAGINAS = 20
TABLA_MARKDOWN = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*\|.+$", re.MULTILINE)
CodigoOcr = Literal[
    "cuota_agotada", "tiempo_agotado", "proveedor_no_disponible", "respuesta_invalida"
]


class PaginaOcr(TypedDict):
    pagina: int
    texto: str
    requiere_revision: bool


class ErrorOcr(Exception):
    def __init__(self, codigo: CodigoOcr):
        super().__init__(codigo)
        self.codigo = codigo


class MistralOcr:
    """Una solicitud por PDF, con reintentos a cargo del operador."""

    def __init__(
        self,
        api_key: str,
        *,
        plazo_total: float = 60,
        confianza_minima: float = 0.8,
        transporte: httpx.AsyncBaseTransport | None = None,
    ):
        if not api_key or not api_key.isascii() or not api_key.isprintable() or " " in api_key:
            raise ValueError("Credencial de Mistral inválida.")
        if not 0 < plazo_total <= 300 or not 0 <= confianza_minima <= 1:
            raise ValueError("Límites de OCR inválidos.")
        self._api_key = api_key
        self._plazo = plazo_total
        self._umbral = confianza_minima
        self._transporte = transporte

    async def extraer_paginas(self, pdf: bytes) -> list[PaginaOcr]:
        total = await asyncio.to_thread(_contar_paginas, pdf)
        try:
            async with asyncio.timeout(self._plazo):
                contenido = await self._extraer(pdf)
            return self._normalizar(contenido, total)
        except ErrorOcr:
            raise
        except (TimeoutError, httpx.TimeoutException):
            raise ErrorOcr("tiempo_agotado") from None
        except httpx.HTTPError:
            raise ErrorOcr("proveedor_no_disponible") from None
        except (ValueError, TypeError, KeyError, RecursionError):
            raise ErrorOcr("respuesta_invalida") from None

    async def _extraer(self, pdf: bytes) -> bytes:
        documento = base64.b64encode(pdf).decode("ascii")
        async with httpx.AsyncClient(
            transport=self._transporte,
            timeout=min(self._plazo, 10),
            follow_redirects=False,
        ) as cliente:
            async with cliente.stream(
                "POST",
                URL,
                headers={"Authorization": f"Bearer {self._api_key}"},
                json={
                    "model": MODELO,
                    "document": {
                        "type": "document_url",
                        "document_url": f"data:application/pdf;base64,{documento}",
                    },
                    "confidence_scores_granularity": "page",
                    "include_image_base64": False,
                    "include_blocks": False,
                },
            ) as respuesta:
                if respuesta.status_code == 429:
                    raise ErrorOcr("cuota_agotada")
                if respuesta.status_code in (408, 504):
                    raise ErrorOcr("tiempo_agotado")
                if respuesta.status_code != 200:
                    raise ErrorOcr("proveedor_no_disponible")
                cuerpo = bytearray()
                async for bloque in respuesta.aiter_bytes():
                    if len(bloque) > MAX_RESPUESTA_BYTES - len(cuerpo):
                        raise ErrorOcr("respuesta_invalida")
                    cuerpo.extend(bloque)
        return bytes(cuerpo)

    def _normalizar(self, contenido: bytes, total: int) -> list[PaginaOcr]:
        datos = json.loads(contenido)
        paginas = datos["pages"]
        if not isinstance(paginas, list) or len(paginas) != total:
            raise ValueError

        resultado: dict[int, PaginaOcr] = {}
        for pagina in paginas:
            if not isinstance(pagina, dict):
                raise ValueError
            indice, texto = pagina["index"], pagina["markdown"]
            if (
                type(indice) is not int
                or not 0 <= indice < total
                or indice in resultado
                or not isinstance(texto, str)
                or "\x00" in texto
            ):
                raise ValueError
            texto.encode("utf-8")
            texto = texto if texto.strip() else ""
            confianza = pagina.get("confidence_scores")
            minima = (
                confianza.get("minimum_page_confidence_score")
                if isinstance(confianza, dict)
                else None
            )
            revision = (
                not texto
                or type(minima) not in (int, float)
                or not self._umbral <= minima <= 1
                or bool(pagina.get("tables"))
                or TABLA_MARKDOWN.search(texto) is not None
            )
            resultado[indice] = {
                "pagina": indice + 1,
                "texto": texto,
                "requiere_revision": revision,
            }
        return [resultado[indice] for indice in range(total)]


def _contar_paginas(pdf: bytes) -> int:
    if not isinstance(pdf, bytes) or not 0 < len(pdf) <= MAX_PDF_BYTES:
        raise ErrorOcr("respuesta_invalida")
    try:
        lector = PdfReader(BytesIO(pdf), strict=True)
        if lector.is_encrypted or not 0 < len(lector.pages) <= MAX_PAGINAS:
            raise ValueError
        return len(lector.pages)
    except Exception:
        raise ErrorOcr("respuesta_invalida") from None

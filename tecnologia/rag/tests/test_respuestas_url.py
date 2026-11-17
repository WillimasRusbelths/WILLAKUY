"""`fuente_url` según J1: HTTP(S), host válido, sin credenciales ni espacios (ejemplos sintéticos).

Mismo criterio que `validar_fuente` del backend y que el patrón OpenAPI del contrato.
"""

import hashlib

import pytest
from willakuy_rag.respuestas.evidencias import (
    EvidenciaInvalida,
    fuentes_numeradas,
    preparar_evidencias,
    url_fuente_valida,
)

VERSION = hashlib.sha256(b"doc sintetico").hexdigest()

VALIDAS = [
    "https://example.org/fixtures/convocatoria-sintetica.pdf",
    "http://example.org/a.pdf",
    "https://example.org",
    "https://example.org:8443/a.pdf?pagina=2#p2",
    "https://example.org?x=1",
    "https://127.0.0.1:8000/a.pdf",
    "https://[::1]:8000/a.pdf",
    "https://sub.example.org/ruta%20con%20codigo.pdf",
]

INVALIDAS = [
    "",
    "https://",
    "http:///a.pdf",
    "https:///a.pdf",
    "https://:443/a.pdf",
    "https://usuario@example.org/a.pdf",
    "https://usuario:clave@example.org/a.pdf",
    "https://:clave@example.org/a.pdf",
    "https://@example.org/a.pdf",
    "https://example.org/con espacio.pdf",
    " https://example.org/a.pdf",
    "https://example.org/a.pdf ",
    "https://example.org/a.pdf\n",
    "https://exa mple.org/a.pdf",
    "https://example.org:99999/a.pdf",
    "https://example.org:abc/a.pdf",
    "HTTPS://example.org/a.pdf",
    "ftp://example.org/a.pdf",
    "javascript:alert(1)",
    "//example.org/a.pdf",
    "example.org/a.pdf",
    "file:///etc/passwd",
]


def fragmento(url):
    return {
        "documento_id": "doc-demo-001",
        "titulo": "Convocatoria sintética de prueba",
        "version": VERSION,
        "pagina": 1,
        "texto": "Pasaje sintético.",
        "fuente_url": url,
        "puntuacion": 0.9,
    }


def fuente(url):
    datos = fragmento(url)
    del datos["puntuacion"]
    return {**datos, "cita_id": "F1"}


@pytest.mark.parametrize("url", VALIDAS)
def test_url_valida_se_acepta(url):
    assert url_fuente_valida(url)
    assert preparar_evidencias([fragmento(url)])[0].fuente_url == url
    assert fuentes_numeradas([fuente(url)])[0].fuente_url == url


@pytest.mark.parametrize("url", INVALIDAS)
def test_url_invalida_se_rechaza_en_ambos_caminos(url):
    assert not url_fuente_valida(url)
    with pytest.raises(EvidenciaInvalida):
        preparar_evidencias([fragmento(url)])
    with pytest.raises(EvidenciaInvalida):
        fuentes_numeradas([fuente(url)])


def test_url_no_texto_se_rechaza():
    for url in (None, 5, b"https://example.org"):
        with pytest.raises(EvidenciaInvalida):
            preparar_evidencias([fragmento(url)])

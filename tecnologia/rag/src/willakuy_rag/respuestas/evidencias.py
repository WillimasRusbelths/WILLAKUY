"""Consulta normalizada y evidencia numerada por el servidor (F1…F5)."""

import hashlib
import re
from typing import Any
from urllib.parse import urlsplit

from willakuy_rag.respuestas.modelos import ID_CITA, Fuente, es_utf8

CONSULTA_MAX = 500
LIMITE_EVIDENCIAS = 5
_SHA256 = frozenset("0123456789abcdef")


class EvidenciaInvalida(ValueError):
    """Un fragmento recuperado no cumple el contrato interno de recuperación."""


def normalizar_consulta(consulta: Any) -> str:
    if not isinstance(consulta, str):
        raise ValueError("La consulta debe ser texto.")
    texto = consulta.strip()
    if not 1 <= len(texto) <= CONSULTA_MAX or not es_utf8(texto):
        raise ValueError("La consulta debe tener de 1 a 500 caracteres.")
    return texto


def _texto(fragmento: dict, campo: str) -> str:
    valor = fragmento.get(campo)
    if not isinstance(valor, str) or not valor.strip() or not es_utf8(valor):
        raise EvidenciaInvalida(f"Fragmento sin {campo} válido.")
    return valor


# Mismo criterio que el backend (`validar_fuente`) y que el patrón OpenAPI de J1.
_URL_J1 = re.compile(r"https?://[^/?#@\s]+(?:[/?#][^\s]*)?")


def url_fuente_valida(url: str) -> bool:
    """HTTP(S) con host, sin credenciales, sin espacios y con puerto válido (J1)."""
    if not _URL_J1.fullmatch(url):
        return False
    try:
        partes = urlsplit(url)
        _ = partes.port  # valida sintaxis y rango del puerto
    except ValueError:
        return False
    return (
        partes.scheme in ("http", "https")
        and bool(partes.hostname)
        and not partes.username
        and not partes.password
    )


def _fuente(fragmento: Any, cita_id: str) -> Fuente:
    """Valida un fragmento (o una fuente ya numerada) y lo convierte en `Fuente`."""
    if not isinstance(fragmento, dict):
        raise EvidenciaInvalida("Fragmento con forma inválida.")
    documento_id = _texto(fragmento, "documento_id")
    titulo = _texto(fragmento, "titulo")
    texto = _texto(fragmento, "texto")
    version = _texto(fragmento, "version")
    fuente_url = _texto(fragmento, "fuente_url")
    pagina = fragmento.get("pagina")
    if len(version) != 64 or not set(version) <= _SHA256:
        raise EvidenciaInvalida("La versión debe ser un SHA-256 hexadecimal.")
    if type(pagina) is not int or pagina < 1:
        raise EvidenciaInvalida("La página debe ser un entero desde 1.")
    if not url_fuente_valida(fuente_url):
        raise EvidenciaInvalida("La URL de la fuente debe ser HTTP(S) con host y sin credenciales.")
    return Fuente(
        cita_id=cita_id,
        documento_id=documento_id,
        titulo=titulo,
        version=version,
        pagina=pagina,
        texto=texto,
        fuente_url=fuente_url,
    )


def preparar_evidencias(fragmentos: Any, limite: int = LIMITE_EVIDENCIAS) -> tuple[Fuente, ...]:
    """Verifica y deduplica fragmentos y les asigna IDs locales a esta solicitud.

    Clave de duplicado: documento, versión, página y hash del texto. Conserva el orden de
    recuperación. Solo se copian campos verificados; la puntuación no sale del servidor.
    """
    if not isinstance(fragmentos, list):
        raise EvidenciaInvalida("La recuperación debe devolver una lista.")
    vistos: set[tuple[str, str, int, str]] = set()
    fuentes: list[Fuente] = []
    for fragmento in fragmentos:
        candidata = _fuente(fragmento, f"F{len(fuentes) + 1}")
        clave = (
            candidata.documento_id,
            candidata.version,
            candidata.pagina,
            hashlib.sha256(candidata.texto.encode()).hexdigest(),
        )
        if clave in vistos:
            continue
        vistos.add(clave)
        if len(fuentes) == limite:
            break
        fuentes.append(candidata)
    return tuple(fuentes)


_CAMPOS_FUENTE = frozenset(
    {"cita_id", "documento_id", "titulo", "version", "pagina", "texto", "fuente_url"}
)


def fuentes_numeradas(fuentes: Any, limite: int = LIMITE_EVIDENCIAS) -> tuple[Fuente, ...]:
    """Valida fuentes que el backend ya recuperó, deduplicó y numeró (contrato J1).

    Exige exactamente las siete claves de `FuenteRespuesta`, IDs `F1…F5` únicos y como máximo
    `limite` entradas. No renumera: la correspondencia con las fuentes finales la fija el
    servidor que las entregó.
    """
    if not isinstance(fuentes, list | tuple) or len(fuentes) > limite:
        raise EvidenciaInvalida("Las fuentes deben ser una lista de hasta cinco elementos.")
    resultado: list[Fuente] = []
    for fuente in fuentes:
        if not isinstance(fuente, dict) or set(fuente) != _CAMPOS_FUENTE:
            raise EvidenciaInvalida("Fuente con campos distintos de los del contrato.")
        cita_id = fuente["cita_id"]
        if not isinstance(cita_id, str) or not ID_CITA.fullmatch(cita_id):
            raise EvidenciaInvalida("Identificador de fuente inválido.")
        resultado.append(_fuente(fuente, cita_id))
    if len({f.cita_id for f in resultado}) != len(resultado):
        raise EvidenciaInvalida("Los identificadores de fuente deben ser únicos.")
    return tuple(resultado)

"""Gramática v1: controles normalizables y filtros literales, sin acceso SQL.

Los valores de una palabra no necesitan comillas. Para valores con espacios o
signos reservados se usan comillas simples o dobles, sin escapes ni inferencias.
La gramática y sus ejemplos están en docs/00-gestion/entrega-henry-s4.md.
"""

import re

from willakuy_backend.asistente_sql_schemas import (
    SolicitudCatalogos,
    SolicitudConsulta,
    SolicitudDetalle,
    SolicitudListado,
)

VERSION_GRAMATICA = "1"
_LITERAL = r"""(?P<literal>"[^"\r\n]{1,200}"|'[^'\r\n]{1,200}'|[\w./:@%+-]{1,200})"""
_CATALOGOS = re.compile(r"qu[eé]\s+ugel\s+est[aá]n\s+disponibles", re.IGNORECASE)
_LISTADO = re.compile(
    rf"(?:qu[eé]\s+plazas\s+vigentes\s+hay|plazas\s+vigentes)(?:\s+en\s+{_LITERAL})?",
    re.IGNORECASE,
)
_DETALLE = re.compile(rf"detalle\s+{_LITERAL}", re.IGNORECASE)


def validar_consulta(consulta: str) -> str:
    """Recorta solo el exterior y valida sin convertir tipos ni exponer la entrada."""
    if not isinstance(consulta, str):
        raise ValueError("La consulta debe ser texto de 1 a 500 caracteres.")
    texto = consulta.strip()
    if not 1 <= len(texto) <= 500:
        raise ValueError("La consulta debe ser texto de 1 a 500 caracteres.")
    return texto


def _literal(match: re.Match[str]) -> str | None:
    valor = match.group("literal")
    if valor is not None and valor.startswith(('"', "'")):
        valor = valor[1:-1]
    return valor


def interpretar(consulta: str) -> SolicitudConsulta | None:
    """Devuelve una operación tipada o None para una pregunta válida no soportada.

    ValueError indica entrada inválida. fullmatch impide ejecutar un prefijo de
    una pregunta mixta. Mayúsculas, tildes de control y separación no cambian el
    contenido capturado de una UGEL o un ID.
    """
    texto = validar_consulta(consulta)
    if texto.startswith("¿"):
        if not texto.endswith("?"):
            return None
        texto = texto[1:-1].strip()
    elif texto.endswith("?"):
        texto = texto[:-1].rstrip()

    if _CATALOGOS.fullmatch(texto):
        return SolicitudCatalogos(operacion="catalogos")
    if match := _LISTADO.fullmatch(texto):
        ugel = _literal(match)
        if ugel is not None and not ugel.strip():
            return None
        return SolicitudListado(operacion="listar", ugel=ugel, pagina=1)
    if match := _DETALLE.fullmatch(texto):
        identificador = _literal(match)
        if identificador is not None and identificador.strip():
            return SolicitudDetalle(operacion="detalle", id=identificador)
    return None

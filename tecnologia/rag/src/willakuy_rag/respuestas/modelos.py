"""Propuesta del generador y respuesta documental (S3 H2).

La validación es estructural: comprueba forma, límites y referencias. No prueba que una
afirmación esté respaldada por el pasaje citado; eso lo evalúa una revisión semántica aparte.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

ID_CITA = re.compile(r"F[1-5]")
MAX_AFIRMACIONES = 3
MAX_TEXTO = 400
MAX_CITAS = 5


def es_utf8(texto: str) -> bool:
    """False si contiene sustitutos Unicode sueltos (válidos en un escape JSON, pero no
    serializables en UTF-8): fallarían después, lejos de su origen."""
    try:
        texto.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


class PropuestaInvalida(ValueError):
    """La propuesta no cumple el contrato; se rechaza íntegra, sin repararla."""


@dataclass(frozen=True)
class Afirmacion:
    texto: str
    citas: tuple[str, ...]


@dataclass(frozen=True)
class Propuesta:
    sin_evidencia: bool
    afirmaciones: tuple[Afirmacion, ...]


@dataclass(frozen=True)
class Fuente:
    """Evidencia resuelta por el servidor; ningún campo proviene del modelo."""

    cita_id: str
    documento_id: str
    titulo: str
    version: str
    pagina: int
    texto: str
    fuente_url: str

    def a_dict(self) -> dict[str, Any]:
        return {
            "cita_id": self.cita_id,
            "documento_id": self.documento_id,
            "titulo": self.titulo,
            "version": self.version,
            "pagina": self.pagina,
            "texto": self.texto,
            "fuente_url": self.fuente_url,
        }


@dataclass(frozen=True)
class SalidaGenerador:
    """Lo que devuelve un generador: la propuesta sin validar y metadatos de procedencia."""

    propuesta: Any
    metadatos: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class RespuestaDocumental:
    consulta: str
    estado: str  # "respondida" | "sin_evidencia"
    afirmaciones: tuple[Afirmacion, ...]
    fuentes: tuple[Fuente, ...]
    metadatos: Mapping[str, str] = field(default_factory=dict, compare=False)

    def a_dict(self) -> dict[str, Any]:
        """Forma del 200 propuesto en D2. Los metadatos de procedencia no forman parte."""
        return {
            "consulta": self.consulta,
            "estado": self.estado,
            "afirmaciones": [{"texto": a.texto, "citas": list(a.citas)} for a in self.afirmaciones],
            "fuentes": [f.a_dict() for f in self.fuentes],
        }


def _exigir_claves(datos: Any, claves: set[str], nombre: str) -> None:
    if not isinstance(datos, dict) or set(datos) != claves:
        raise PropuestaInvalida(f"{nombre} debe ser un objeto con exactamente {sorted(claves)}.")


def validar_propuesta(datos: Any, ids_validos: frozenset[str]) -> Propuesta:
    """Valida la propuesta ya decodificada. `ids_validos` son los IDs suministrados al modelo."""
    _exigir_claves(datos, {"sin_evidencia", "afirmaciones"}, "La propuesta")
    sin_evidencia = datos["sin_evidencia"]
    afirmaciones = datos["afirmaciones"]
    if type(sin_evidencia) is not bool:
        raise PropuestaInvalida("sin_evidencia debe ser booleano.")
    if not isinstance(afirmaciones, list):
        raise PropuestaInvalida("afirmaciones debe ser una lista.")
    if sin_evidencia:
        if afirmaciones:
            raise PropuestaInvalida("sin_evidencia exige una lista de afirmaciones vacía.")
        return Propuesta(True, ())
    if not 1 <= len(afirmaciones) <= MAX_AFIRMACIONES:
        raise PropuestaInvalida("Se requieren de 1 a 3 afirmaciones.")
    return Propuesta(False, tuple(_afirmacion(item, ids_validos) for item in afirmaciones))


def _afirmacion(item: Any, ids_validos: frozenset[str]) -> Afirmacion:
    _exigir_claves(item, {"texto", "citas"}, "Cada afirmación")
    texto, citas = item["texto"], item["citas"]
    if (
        not isinstance(texto, str)
        or not texto.strip()
        or len(texto) > MAX_TEXTO
        or not es_utf8(texto)
    ):
        raise PropuestaInvalida("El texto de una afirmación debe tener de 1 a 400 caracteres.")
    if not isinstance(citas, list) or not 1 <= len(citas) <= MAX_CITAS:
        raise PropuestaInvalida("Cada afirmación requiere de 1 a 5 citas.")
    for cita in citas:
        if not isinstance(cita, str) or not ID_CITA.fullmatch(cita):
            raise PropuestaInvalida("Referencia de cita con formato inválido.")
        if cita not in ids_validos:
            raise PropuestaInvalida("Referencia a evidencia que no se suministró.")
    if len(set(citas)) != len(citas):
        raise PropuestaInvalida("Las citas de una afirmación deben ser únicas.")
    return Afirmacion(texto, tuple(citas))

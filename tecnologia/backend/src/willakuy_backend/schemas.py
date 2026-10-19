import re
from datetime import date
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_validator


def entero_http(value: object) -> int:
    if isinstance(value, str) and re.fullmatch(r"[+-]?[0-9]+", value):
        return int(value)
    if type(value) is int:
        return value
    raise ValueError("Se requiere un entero")


Pagina = Annotated[int, BeforeValidator(entero_http), Field(ge=1)]
Limite = Annotated[int, BeforeValidator(entero_http), Field(ge=1, le=5)]
Consulta = Annotated[str, Field(min_length=1, max_length=500, pattern=r"\S")]


def validar_fuente(value: str) -> str:
    try:
        parsed = urlsplit(value)
        valid = (
            parsed.scheme in {"http", "https"}
            and bool(parsed.hostname)
            and not parsed.username
            and not parsed.password
            and not any(c.isspace() for c in value)
        )
        # Acceder a port tambien valida su sintaxis y rango.
        _ = parsed.port
    except ValueError:
        valid = False
    if not valid:
        raise ValueError("Se requiere una URL de fuente HTTP(S) valida sin credenciales")
    return value


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)


class Error(Modelo):
    codigo: str
    mensaje: str
    id_solicitud: str


class Salud(Modelo):
    estado: Literal["disponible"] = "disponible"


class Catalogos(Modelo):
    ugels: list[str]


class Plaza(Modelo):
    id: str = Field(min_length=1)
    codigo: str
    institucion: str
    ugel: str
    cargo: str
    fecha_publicacion: date
    fecha_cierre: date
    estado: Literal["VIGENTE", "VENCIDA", "CERRADA"]
    fuente_url: str = Field(json_schema_extra={"format": "uri"})

    _fuente = field_validator("fuente_url")(validar_fuente)

    @field_validator("fecha_publicacion", "fecha_cierre", mode="before")
    @classmethod
    def fecha_iso(cls, value: object) -> object:
        if isinstance(value, str) and not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError("La fecha debe usar AAAA-MM-DD")
        return value


class ListadoPlazas(Modelo):
    total: int = Field(ge=0)
    pagina: int = Field(ge=1)
    tamano: Literal[20] = 20
    plazas: list[Plaza] = Field(max_length=20)


class Fragmento(Modelo):
    model_config = ConfigDict(extra="forbid", strict=True)
    documento_id: str
    titulo: str
    version: str = Field(pattern=r"^[a-f0-9]{64}$")
    pagina: int = Field(ge=1)
    texto: str
    fuente_url: str = Field(json_schema_extra={"format": "uri"})
    puntuacion: float = Field(allow_inf_nan=False)

    _fuente = field_validator("fuente_url")(validar_fuente)


class BusquedaDocumental(Modelo):
    consulta: str
    resultados: list[Fragmento] = Field(max_length=5)

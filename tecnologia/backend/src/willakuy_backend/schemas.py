import re
from datetime import date, datetime
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_validator, model_validator


def entero_http(value: object) -> int:
    if isinstance(value, str) and re.fullmatch(r"[+-]?[0-9]+", value):
        return int(value)
    if type(value) is int:
        return value
    raise ValueError("Se requiere un entero")


Pagina = Annotated[int, BeforeValidator(entero_http), Field(ge=1)]
Limite = Annotated[int, BeforeValidator(entero_http), Field(ge=1, le=5)]
Consulta = Annotated[str, Field(min_length=1, max_length=500, pattern=r"\S")]
ConsultaCatalogo = Annotated[str, Field(min_length=1, max_length=200, pattern=r"\S")]
EtiquetaCatalogo = Annotated[str, Field(min_length=1, max_length=100, pattern=r"\S")]
AnioCatalogo = Annotated[int, BeforeValidator(entero_http), Field(ge=1900, le=9999)]
PaginaCatalogo = Annotated[int, BeforeValidator(entero_http), Field(ge=1, le=2147483647)]
PublicacionId = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]{1,80}$")]
DocumentoId = Annotated[str, Field(min_length=1, max_length=200, pattern=r"\S")]
VersionDocumento = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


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


class ResumenPublicacion(Modelo):
    id: PublicacionId
    titulo: str = Field(min_length=1, pattern=r"\S")
    tipo: EtiquetaCatalogo
    fecha_publicacion: date
    ugel: EtiquetaCatalogo | None
    fuente_url: str = Field(json_schema_extra={"format": "uri"})
    version: VersionDocumento

    _fuente = field_validator("fuente_url")(validar_fuente)


class FichaPublicacion(ResumenPublicacion):
    relacionadas: list[ResumenPublicacion]


class PaginaPublicaciones(Modelo):
    items: list[ResumenPublicacion] = Field(max_length=20)
    pagina: PaginaCatalogo
    tamano: Literal[20]
    total: int = Field(ge=0)


class OpcionesPublicaciones(Modelo):
    tipos: list[EtiquetaCatalogo]
    anios: list[AnioCatalogo]
    ugels: list[EtiquetaCatalogo]


AlcanceSeguimiento = Literal["documento", "convocatoria"]


class SolicitudInstalacion(Modelo):
    transporte: Literal["cabecera", "cookie"]


class Instalacion(Modelo):
    transporte: Literal["cabecera", "cookie"]
    # Solo con transporte "cabecera"; en "cookie" viaja como cookie HttpOnly.
    credencial: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{43}$")] | None = None


class Seguimiento(Modelo):
    alcance: AlcanceSeguimiento
    creado_en: datetime
    publicacion: ResumenPublicacion


class ListadoSeguimientos(Modelo):
    items: list[Seguimiento]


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


class SolicitudRespuesta(Modelo):
    model_config = ConfigDict(extra="forbid", strict=True)
    consulta: str = Field(min_length=1, max_length=500, pattern=r"\S")

    @field_validator("consulta", mode="before")
    @classmethod
    def normalizar(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class FuenteRespuesta(Modelo):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    cita_id: str = Field(pattern=r"^F[1-5]$")
    documento_id: str = Field(min_length=1, pattern=r"\S")
    titulo: str = Field(min_length=1, pattern=r"\S")
    version: str = Field(pattern=r"^[a-f0-9]{64}$")
    pagina: int = Field(ge=1)
    texto: str = Field(min_length=1, pattern=r"\S")
    fuente_url: str = Field(
        pattern=r"^https?://[^/?#@\s]+(?:[/?#][^\s]*)?$",
        json_schema_extra={"format": "uri"},
    )

    _fuente = field_validator("fuente_url")(validar_fuente)


class Afirmacion(Modelo):
    model_config = ConfigDict(extra="forbid", strict=True)
    texto: str = Field(min_length=1, max_length=400, pattern=r"\S")
    citas: list[Annotated[str, Field(pattern=r"^F[1-5]$")]] = Field(min_length=1, max_length=5)

    @field_validator("citas")
    @classmethod
    def unicas(cls, value: list[str]) -> list[str]:
        if len(value) != len(set(value)):
            raise ValueError("Referencias repetidas")
        return value


class RespuestaDocumental(Modelo):
    model_config = ConfigDict(extra="forbid", strict=True)
    consulta: str = Field(min_length=1, max_length=500, pattern=r"\S")
    estado: Literal["respondida", "sin_evidencia"]
    afirmaciones: list[Afirmacion] = Field(max_length=3)
    fuentes: list[FuenteRespuesta] = Field(max_length=5)

    @model_validator(mode="after")
    def coherencia(self) -> "RespuestaDocumental":
        if self.estado == "sin_evidencia":
            if self.afirmaciones or self.fuentes:
                raise ValueError("Abstencion con contenido")
            return self
        ids = [f.cita_id for f in self.fuentes]
        referencias = {c for a in self.afirmaciones for c in a.citas}
        if not self.afirmaciones or not ids or len(ids) != len(set(ids)) or referencias != set(ids):
            raise ValueError("Afirmaciones y fuentes incompatibles")
        return self


class ErrorGeneracion(Error):
    fuentes: list[FuenteRespuesta] = Field(max_length=5)


AvisoId = Annotated[int, BeforeValidator(entero_http), Field(ge=1, le=9223372036854775807)]


class Aviso(Modelo):
    id: AvisoId
    motivo: Literal["nueva_version", "publicacion_relacionada"]
    creado_en: datetime
    leido_en: datetime | None
    # Versión publicada en el evento; publicacion.version es la vigente al consultar.
    version: VersionDocumento
    relacionada_con: PublicacionId | None
    publicacion: ResumenPublicacion


class ListadoAvisos(Modelo):
    items: list[Aviso] = Field(max_length=20)
    pagina: PaginaCatalogo
    tamano: Literal[20]
    total: int = Field(ge=0)
    pendientes: int = Field(ge=0)

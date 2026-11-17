"""Ruta HTTP del asistente de plazas y traducción de los errores SQL."""

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

from willakuy_backend.asistente_plazas.servicio import ConsultaNoSoportada, ConsultaResuelta
from willakuy_backend.asistente_sql import MENSAJES
from willakuy_backend.asistente_sql_schemas import ErrorConsulta
from willakuy_backend.schemas import Error

router = APIRouter()

ESTADOS_HTTP = {
    "ENTRADA_INVALIDA": 422,
    "NO_ENCONTRADO": 404,
    "ERROR_INTERNO": 500,
    "HERRAMIENTA_DESHABILITADA": 503,
    "SERVICIO_NO_DISPONIBLE": 503,
    "TIEMPO_AGOTADO": 504,
}


class SolicitudAsistentePlazas(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    consulta: str = Field(min_length=1, max_length=500)

    @field_validator("consulta", mode="before")
    @classmethod
    def recortar_consulta(cls, texto: object) -> object:
        return texto.strip() if isinstance(texto, str) else texto


@router.post(
    "/api/v1/asistente/plazas",
    operation_id="consultarAsistentePlazas",
    response_model=ConsultaResuelta | ConsultaNoSoportada,
    responses={status: {"model": Error} for status in sorted(set(ESTADOS_HTTP.values()))},
)
async def consultar_plazas(entrada: SolicitudAsistentePlazas, request: Request):
    if request.query_params:
        raise HTTPException(422)

    try:
        resultado = await request.app.state.asistente_plazas.consultar(entrada.consulta)
    except Exception:
        codigo = "ERROR_INTERNO"
    else:
        if not isinstance(resultado, ErrorConsulta):
            return resultado
        codigo = resultado.error.codigo

    mensaje = MENSAJES[codigo]
    if codigo == "ERROR_INTERNO":
        mensaje = "No se pudo procesar la solicitud."
    elif codigo == "ENTRADA_INVALIDA":
        mensaje = "Revise los parametros de entrada."
    return JSONResponse(
        status_code=ESTADOS_HTTP[codigo],
        content=Error(
            codigo=codigo, mensaje=mensaje, id_solicitud=request.state.id_solicitud
        ).model_dump(),
    )

from dataclasses import dataclass
from functools import partial
from hmac import compare_digest
from typing import Any

from google.auth.exceptions import GoogleAuthError, TransportError
from google.auth.transport.requests import Request
from google.oauth2 import id_token


class CredencialInvalida(ValueError):
    pass


class GoogleNoDisponible(RuntimeError):
    pass


@dataclass(frozen=True)
class IdentidadGoogle:
    sub: str
    correo: str


def normalizar_correo(valor: str) -> str:
    correo = valor.strip().lower()
    local, separador, dominio = correo.partition("@")
    if (
        not separador
        or not local
        or not dominio
        or "@" in dominio
        or len(correo) > 254
        or any(caracter.isspace() or ord(caracter) < 32 for caracter in correo)
    ):
        raise ValueError("Ingrese un correo válido.")
    return correo


def identidad_autoritativa(datos: dict[str, Any], nonce: str) -> IdentidadGoogle:
    sub = datos.get("sub")
    recibido = datos.get("nonce")
    correo = datos.get("email")
    if (
        not isinstance(sub, str)
        or not sub
        or len(sub) > 255
        or not isinstance(recibido, str)
        or not compare_digest(recibido.encode(), nonce.encode())
        or not isinstance(correo, str)
        or datos.get("email_verified") is not True
    ):
        raise CredencialInvalida
    try:
        correo = normalizar_correo(correo)
    except ValueError:
        raise CredencialInvalida from None
    dominio = correo.rsplit("@", 1)[1]
    alojado = datos.get("hd")
    if dominio != "gmail.com" and (not isinstance(alojado, str) or alojado.lower() != dominio):
        raise CredencialInvalida
    return IdentidadGoogle(sub, correo)


def verificar(credential: str, audiencia: str, nonce: str) -> IdentidadGoogle:
    """La biblioteca de Google verifica la firma, issuer, audience y expiración."""
    if credential.count(".") != 2:
        raise CredencialInvalida
    try:
        datos = id_token.verify_oauth2_token(
            credential,
            partial(Request(), timeout=5),
            audience=audiencia,
        )
    except TransportError:
        raise GoogleNoDisponible from None
    except (ValueError, GoogleAuthError):
        raise CredencialInvalida from None
    return identidad_autoritativa(datos, nonce)

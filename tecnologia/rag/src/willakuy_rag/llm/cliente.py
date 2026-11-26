"""Transporte propuesto para un proveedor externo con API tipo chat-completions (S3, H1/H2).

PROPUESTA NO APROBADA ni lista para integrar: requiere declarar `httpx` como dependencia
runtime (Juanjo) y coordinar el contrato. No lee el entorno: el backend le pasa parámetros
explícitos. Hace una única petición, sin reintentos, redirecciones ni streaming.
"""

import asyncio
import json
from urllib.parse import urlsplit

from willakuy_rag.respuestas.errores import GeneracionError, MotivoGeneracion
from willakuy_rag.respuestas.modelos import SalidaGenerador
from willakuy_rag.utils import RagUnavailableError

RUTA = "/chat/completions"
LOOPBACK = frozenset({"localhost", "127.0.0.1", "::1"})
METADATOS = ("model", "id", "created", "system_fingerprint")
TOKENS = ("prompt_tokens", "completion_tokens", "total_tokens")


def _validar_base(base_url: str) -> str:
    # urlsplit descarta en silencio tabuladores y saltos de línea: se rechazan antes.
    if not isinstance(base_url, str) or not base_url.isascii() or not base_url.isprintable():
        raise ValueError("URL del proveedor inválida.")
    if " " in base_url:
        raise ValueError("URL del proveedor inválida.")
    try:
        partes = urlsplit(base_url)
        host, _ = partes.hostname, partes.port
    except ValueError:
        raise ValueError("URL del proveedor inválida.") from None
    if (
        partes.scheme not in ("https", "http")
        or not host
        or partes.username is not None
        or partes.password is not None
        or partes.query
        or partes.fragment
        or (partes.scheme == "http" and host not in LOOPBACK)
    ):
        raise ValueError(
            "La URL del proveedor debe ser HTTPS (HTTP solo en loopback) y sin credenciales."
        )
    return base_url.rstrip("/") + RUTA


class ClienteChatCompletions:
    """Genera una propuesta con una sola llamada HTTP acotada por un plazo total real."""

    def __init__(
        self,
        *,
        base_url: str,
        modelo: str,
        api_key: str,
        plazo_total: float = 20.0,
        conexion: float = 2.0,
        max_respuesta: int = 64 * 1024,
        max_tokens: int = 256,
        transporte=None,  # solo tests: httpx.MockTransport o equivalente
    ):
        try:
            import httpx
        except ImportError:
            raise RagUnavailableError("Cliente LLM no disponible.") from None
        self._httpx = httpx
        self._url = _validar_base(base_url)
        if not isinstance(modelo, str) or not modelo.strip() or not modelo.isprintable():
            raise ValueError("Modelo del proveedor inválido.")
        if (
            not isinstance(api_key, str)
            or not api_key
            or not api_key.isascii()
            or not api_key.isprintable()
            or " " in api_key
        ):
            raise ValueError("Clave del proveedor inválida.")
        if not 0 < conexion <= plazo_total or max_respuesta < 1 or max_tokens < 1:
            raise ValueError("Límites del cliente LLM inválidos.")
        self._modelo = modelo
        self._api_key = api_key
        self._plazo_total = plazo_total
        self._conexion = conexion
        self._max_respuesta = max_respuesta
        self._max_tokens = max_tokens
        self._transporte = transporte
        # Cargar el almacén de certificados cuesta ~1 s: se hace una vez aquí (arranque), no en
        # cada llamada, donde bloquearía el event loop y consumiría el plazo. Sigue verificado.
        self._verify = httpx.create_ssl_context() if transporte is None else True

    def __repr__(self) -> str:
        return f"ClienteChatCompletions(modelo={self._modelo!r}, clave=<oculta>)"

    async def generar(self, mensajes: list[dict[str, str]]) -> SalidaGenerador:
        """`plazo_total` cubre conexión, envío y lectura completa del cuerpo."""
        httpx = self._httpx
        try:
            async with asyncio.timeout(self._plazo_total):
                return await self._llamar(mensajes)
        except GeneracionError:
            raise
        except (TimeoutError, httpx.TimeoutException):
            raise GeneracionError(MotivoGeneracion.AGOTADO) from None
        except httpx.HTTPError:
            raise GeneracionError(MotivoGeneracion.CONEXION) from None
        except Exception:
            # Nada inesperado (URL inválida, flujo ya consumido, recursión) sale en crudo:
            # el mensaje podría incluir la URL, cabeceras o el cuerpo del proveedor.
            raise GeneracionError(MotivoGeneracion.RESPUESTA_INVALIDA) from None

    def _cuerpo(self, mensajes: list[dict[str, str]]) -> dict:
        return {
            "model": self._modelo,
            "messages": mensajes,
            "temperature": 0,
            "max_tokens": self._max_tokens,
            "stream": False,
        }

    async def _llamar(self, mensajes: list[dict[str, str]]) -> SalidaGenerador:
        httpx = self._httpx
        cuerpo = self._cuerpo(mensajes)
        async with httpx.AsyncClient(
            transport=self._transporte,
            verify=self._verify,
            timeout=httpx.Timeout(self._plazo_total, connect=self._conexion),
            follow_redirects=False,
        ) as cliente:
            async with cliente.stream(
                "POST",
                self._url,
                json=cuerpo,
                headers={"Authorization": f"Bearer {self._api_key}"},
            ) as respuesta:
                self._comprobar_estado(respuesta.status_code)
                declarado = respuesta.headers.get("content-length", "")
                if declarado.isdigit() and int(declarado) > self._max_respuesta:
                    raise GeneracionError(MotivoGeneracion.RESPUESTA_INVALIDA)
                recibido = bytearray()
                async for trozo in respuesta.aiter_bytes():
                    recibido += trozo
                    if len(recibido) > self._max_respuesta:
                        raise GeneracionError(MotivoGeneracion.RESPUESTA_INVALIDA)
        return self._interpretar(bytes(recibido))

    @staticmethod
    def _comprobar_estado(estado: int) -> None:
        if estado == 200:
            return
        if estado == 429:
            raise GeneracionError(MotivoGeneracion.PROVEEDOR_LIMITADO)
        if estado in (401, 403, 404):
            raise GeneracionError(MotivoGeneracion.NO_CONFIGURADO)
        if estado == 408:
            raise GeneracionError(MotivoGeneracion.AGOTADO)
        raise GeneracionError(MotivoGeneracion.RESPUESTA_INVALIDA)

    @staticmethod
    def _interpretar(crudo: bytes) -> SalidaGenerador:
        formato = (ValueError, KeyError, IndexError, TypeError, AttributeError, RecursionError)
        try:
            datos = json.loads(crudo)
            opcion = datos["choices"][0]
            terminacion = opcion.get("finish_reason")
            contenido = opcion["message"]["content"]
        except formato:
            raise GeneracionError(MotivoGeneracion.RESPUESTA_INVALIDA) from None
        # Los metadatos acompañan también al rechazo: sirven para diagnosticar (p. ej. `length`).
        metadatos = _metadatos(datos, terminacion)
        if terminacion != "stop":
            raise GeneracionError(MotivoGeneracion.RESPUESTA_INVALIDA, metadatos=metadatos)
        try:
            propuesta = json.loads(contenido)
        except formato:
            raise GeneracionError(
                MotivoGeneracion.RESPUESTA_INVALIDA, metadatos=metadatos
            ) from None
        return SalidaGenerador(propuesta, metadatos)


def _escalar(valor) -> str | None:
    if isinstance(valor, bool) or not isinstance(valor, str | int):
        return None
    return str(valor)[:200]


def _metadatos(datos: dict, terminacion) -> dict[str, str]:
    """Copia solo escalares de una lista fija: nunca el contenido ni el cuerpo."""
    metadatos = {}
    for clave in METADATOS:
        valor = _escalar(datos.get(clave))
        if valor is not None:
            metadatos[clave] = valor
    if (valor := _escalar(terminacion)) is not None:
        metadatos["finish_reason"] = valor
    uso = datos.get("usage")
    if isinstance(uso, dict):
        for clave in TOKENS:
            if isinstance(uso.get(clave), int) and not isinstance(uso[clave], bool):
                metadatos[clave] = str(uso[clave])
        detalle = uso.get("completion_tokens_details")
        razonamiento = detalle.get("reasoning_tokens") if isinstance(detalle, dict) else None
        if isinstance(razonamiento, int) and not isinstance(razonamiento, bool):
            metadatos["reasoning_tokens"] = str(razonamiento)
    return metadatos

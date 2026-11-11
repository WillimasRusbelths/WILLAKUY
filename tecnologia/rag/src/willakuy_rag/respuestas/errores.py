"""Fallos de generación con motivo interno. Los mensajes son fijos: nunca incluyen datos del
proveedor, de la clave ni del cuerpo de la respuesta."""

from enum import StrEnum


class MotivoGeneracion(StrEnum):
    """Motivo interno para registros y evaluación; el cliente HTTP no lo ve."""

    PROVEEDOR_LIMITADO = "proveedor_limitado"  # límite de tasa/cuota del proveedor (HTTP 429)
    NO_CONFIGURADO = "no_configurado"  # clave rechazada, modelo o ruta inexistente
    CONEXION = "conexion"  # sin respuesta HTTP: red, DNS o TLS
    AGOTADO = "agotado"  # plazo total de la llamada excedido
    RESPUESTA_INVALIDA = "respuesta_invalida"  # 5xx, exceso de tamaño, JSON ilegible, truncada
    PROPUESTA_INVALIDA = "propuesta_invalida"  # esquema o citas inválidos
    CONTEXTO_EXCEDIDO = "contexto_excedido"  # ningún fragmento cabe en el presupuesto


MENSAJE_FIJO = "No se pudo generar la respuesta."


class GeneracionError(Exception):
    """Fallo técnico de generación. Nunca equivale a una abstención.

    `fuentes` conserva la evidencia confiable ya obtenida por el servidor. `metadatos` son
    escalares de procedencia (modelo, `finish_reason`, tokens) para diagnóstico; nunca el
    cuerpo ni el contenido del proveedor, y tampoco forman parte del mensaje.
    """

    def __init__(self, motivo: MotivoGeneracion, fuentes=(), metadatos=None):
        super().__init__(MENSAJE_FIJO)
        self.motivo = MotivoGeneracion(motivo)
        self.fuentes = tuple(fuentes)
        self.metadatos = dict(metadatos or {})


class GeneracionAgotada(GeneracionError, TimeoutError):
    """Plazo agotado. Hereda de `TimeoutError` para que el backend lo trate como 504 (J1)
    sin inspeccionar `motivo`; sigue siendo un `GeneracionError` con evidencia confiable."""

    def __init__(self, fuentes=(), metadatos=None):
        super().__init__(MotivoGeneracion.AGOTADO, fuentes, metadatos)

class RagUnavailableError(Exception):
    """DB, índice o modelo indisponible/incompatible; el backend responde 503."""


class PdfIngestionError(ValueError):
    """Archivo o metadatos inválidos; no se ha indexado el documento."""

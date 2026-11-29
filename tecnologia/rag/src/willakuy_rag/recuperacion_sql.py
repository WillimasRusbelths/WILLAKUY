"""Persistencia de páginas OCR y recuperación textual del perfil de nube."""

import asyncio
import hashlib
import os
import re
from collections.abc import Awaitable, Callable, Mapping, Sequence
from io import BytesIO
from urllib.parse import urlsplit

import psycopg
from psycopg.conninfo import conninfo_to_dict
from psycopg.rows import dict_row
from pypdf import PdfReader

from willakuy_rag.utils import PdfIngestionError, RagUnavailableError

_FALLOS_OCR = {
    "cuota_agotada",
    "tiempo_agotado",
    "proveedor_no_disponible",
    "respuesta_invalida",
}
_IDENTIFICADOR = re.compile(
    r"\b(?=[a-z0-9.-]*[a-z])(?=[a-z0-9.-]*[0-9])[a-z0-9]+(?:[.-][a-z0-9]+)+\b",
    re.IGNORECASE,
)
_PREGUNTA = re.compile(r"^¿|\?$|^(?:cómo|cuándo|cuánto|dónde|qué|quién|cuál)\b", re.IGNORECASE)
_EQUIVALENCIAS = (
    (re.compile(r"\bpapeles?\b", re.IGNORECASE), "requisito formulario documento"),
    (re.compile(r"\bdocumentos?\b", re.IGNORECASE), "documental documentación"),
    (re.compile(r"\breclamar\b", re.IGNORECASE), "reclamo reclamación"),
    (re.compile(r"\brevis(?:a|an|ar)\b", re.IGNORECASE), "revisión"),
    (re.compile(r"\bcorrecci[oó]n(?:es)?\b", re.IGNORECASE), "corrige errata"),
)
_BUSQUEDA = """
WITH consulta AS (
    SELECT websearch_to_tsquery('spanish', %(consulta)s) AS exacta,
           replace(plainto_tsquery('spanish', %(pregunta)s)::text, ' & ', ' | ')::tsquery
               AS flexible
)
SELECT v.documento_id, v.titulo, v.version, p.pagina, p.texto, v.fuente_url,
       GREATEST(ts_rank_cd(p.lexemas, consulta.exacta),
                ts_rank_cd(p.lexemas, consulta.flexible))::double precision AS puntuacion
FROM documento_sql_version AS v
JOIN documento_sql_pagina AS p USING (corpus, documento_id, version)
CROSS JOIN consulta
WHERE v.corpus = %(corpus)s AND v.activo AND p.revisada
  AND (v.numero_normalizado = ANY(%(numeros)s)
       OR p.lexemas @@ consulta.exacta OR p.lexemas @@ consulta.flexible)
ORDER BY (v.numero_normalizado = ANY(%(numeros)s)) DESC NULLS LAST,
         (p.lexemas @@ consulta.exacta) DESC,
         puntuacion DESC, v.documento_id, p.pagina
LIMIT %(limite)s
"""


def _normalizar_numero(numero: str) -> str:
    sin_prefijo = re.sub(r"^n\s*[.°º]+\s*", "", numero.casefold().strip())
    return re.sub(r"[^a-z0-9]", "", sin_prefijo)


class RecuperadorSql:
    def __init__(self, database_url: str, corpus: str):
        url = database_url.replace("postgresql+psycopg://", "postgresql://", 1)
        try:
            if not url.startswith(("postgresql://", "postgres://")):
                raise ValueError
            conninfo_to_dict(url)
        except (ValueError, psycopg.Error):
            raise ValueError("DATABASE_URL debe identificar PostgreSQL.") from None
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", corpus):
            raise ValueError("RAG_CORPUS inválido.")
        self._url = url
        self.corpus = corpus

    async def preparar(self) -> None:
        await self.comprobar_disponibilidad()

    async def comprobar_disponibilidad(self) -> None:
        await asyncio.to_thread(self._buscar, "", 1)

    async def buscar(self, consulta: str, limite: int = 5) -> list[dict]:
        if (
            not isinstance(consulta, str)
            or not consulta.strip()
            or len(consulta) > 500
            or type(limite) is not int
            or not 1 <= limite <= 5
        ):
            raise ValueError("Consulta no vacía de hasta 500 caracteres y límite 1..5 requeridos.")
        return await asyncio.to_thread(self._buscar, consulta, limite)

    def _conectar(self, **kwargs):
        return psycopg.connect(
            self._url, connect_timeout=3, options="-c statement_timeout=5000", **kwargs
        )

    def _buscar(self, consulta: str, limite: int) -> list[dict]:
        consulta = consulta.strip()
        pregunta = ""
        if _PREGUNTA.search(consulta):
            equivalencias = [texto for patron, texto in _EQUIVALENCIAS if patron.search(consulta)]
            pregunta = " ".join((consulta, *equivalencias))
        numeros = [_normalizar_numero(consulta)]
        if pregunta or consulta.casefold().startswith(("busca ", "buscar ")):
            numeros.extend(
                _normalizar_numero(numero) for numero in _IDENTIFICADOR.findall(consulta)
            )
        parametros = {
            "corpus": self.corpus,
            "consulta": consulta,
            "pregunta": pregunta,
            "numeros": numeros,
            "limite": limite,
        }
        try:
            with self._conectar(row_factory=dict_row) as conn:
                return conn.execute(_BUSQUEDA, parametros).fetchall()
        except psycopg.Error:
            raise RagUnavailableError("Almacenamiento documental no disponible.") from None

    async def incorporar(
        self,
        pdf: bytes,
        *,
        documento_id: str,
        titulo: str,
        fuente_url: str,
        extraer_paginas: Callable[[bytes], Awaitable[Sequence[Mapping[str, object]]]],
        numero: str | None = None,
        reintentar: bool = False,
    ) -> dict:
        """Reserva una versión antes de llamar al adaptador. El operador controla el reintento."""
        documento_id, titulo = documento_id.strip(), titulo.strip()
        paginas = await asyncio.to_thread(_validar_pdf, pdf, documento_id, titulo, fuente_url)
        version = hashlib.sha256(pdf).hexdigest()
        identidad = (self.corpus, documento_id, version)
        salida = {"documento_id": documento_id, "version": version, "paginas": paginas}
        estado_previo = await asyncio.to_thread(
            self._reservar, identidad, titulo, fuente_url, numero, paginas, reintentar
        )
        if estado_previo is not None:
            return {**salida, "estado": estado_previo, "reutilizada": True}

        try:
            extraidas = _validar_paginas(await extraer_paginas(pdf), paginas)
        except asyncio.CancelledError:
            await asyncio.shield(
                asyncio.to_thread(self._guardar_extraccion, identidad, "tiempo_agotado", ())
            )
            raise
        except Exception as error:
            codigo = getattr(error, "codigo", None)
            if not isinstance(codigo, str) or codigo not in _FALLOS_OCR:
                if isinstance(error, TimeoutError):
                    codigo = "tiempo_agotado"
                elif isinstance(error, PdfIngestionError):
                    codigo = "respuesta_invalida"
                else:
                    codigo = "proveedor_no_disponible"
            await asyncio.to_thread(self._guardar_extraccion, identidad, codigo, ())
            return {**salida, "estado": codigo, "reutilizada": False}

        await asyncio.to_thread(self._guardar_extraccion, identidad, "extraida", extraidas)
        return {**salida, "estado": "extraida", "reutilizada": False}

    def _reservar(self, identidad, titulo, fuente_url, numero, paginas, reintentar):
        with self._conectar() as conn:
            cursor = conn.execute(
                """
                INSERT INTO documento_sql_version
                  (corpus, documento_id, version, titulo, fuente_url, numero_normalizado,
                   paginas, estado)
                VALUES (%s, %s, %s, %s, %s, %s, %s, 'pendiente_ocr')
                ON CONFLICT (corpus, documento_id, version) DO UPDATE
                  SET estado = 'pendiente_ocr'
                  WHERE %s AND documento_sql_version.estado = ANY(%s)
                RETURNING estado
                """,
                (
                    *identidad,
                    titulo,
                    fuente_url,
                    _normalizar_numero(numero or "") or None,
                    paginas,
                    reintentar,
                    sorted(_FALLOS_OCR),
                ),
            )
            if cursor.fetchone() is not None:
                return None
            (estado,) = conn.execute(
                """
                SELECT estado FROM documento_sql_version
                WHERE (corpus, documento_id, version) = (%s, %s, %s)
                """,
                identidad,
            ).fetchone()
            return estado

    def _guardar_extraccion(self, identidad, estado, paginas):
        with self._conectar() as conn:
            if paginas:
                with conn.cursor() as cursor:
                    cursor.executemany(
                        """
                        INSERT INTO documento_sql_pagina
                          (corpus, documento_id, version, pagina, texto, requiere_revision)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        [(*identidad, *pagina) for pagina in paginas],
                    )
            conn.execute(
                """
                UPDATE documento_sql_version SET estado = %s
                WHERE (corpus, documento_id, version) = (%s, %s, %s)
                """,
                (estado, *identidad),
            )

    async def publicar(self, documento_id: str, version: str, paginas_revisadas: Sequence[int]):
        """Activa la versión y hace visibles solo las páginas que aprobó el operador."""
        if not paginas_revisadas or any(type(p) is not int or p < 1 for p in paginas_revisadas):
            raise PdfIngestionError("Se requieren páginas revisadas válidas.")
        await asyncio.to_thread(
            self._publicar, (self.corpus, documento_id, version), set(paginas_revisadas)
        )

    def _publicar(self, identidad, seleccion):
        with self._conectar() as conn:
            conn.execute(
                "SELECT pg_advisory_xact_lock(hashtext(%s), hashtext(%s))",
                identidad[:2],
            )
            cursor = conn.execute(
                """
                SELECT 1 FROM documento_sql_version
                WHERE (corpus, documento_id, version) = (%s, %s, %s) AND estado = 'extraida'
                """,
                identidad,
            )
            if cursor.fetchone() is None:
                raise PdfIngestionError("La versión debe estar extraída antes de publicarse.")
            cursor = conn.execute(
                """
                UPDATE documento_sql_pagina SET revisada = pagina = ANY(%s)
                WHERE (corpus, documento_id, version) = (%s, %s, %s)
                  AND length(btrim(texto)) > 0
                RETURNING pagina, revisada
                """,
                (sorted(seleccion), *identidad),
            )
            if {pagina for pagina, revisada in cursor.fetchall() if revisada} != seleccion:
                raise PdfIngestionError("Una página seleccionada no existe o no contiene texto.")
            conn.execute(
                """UPDATE documento_sql_version SET activo = false
                   WHERE corpus = %s AND documento_id = %s AND activo AND version <> %s""",
                identidad,
            )
            conn.execute(
                """UPDATE documento_sql_version SET activo = true
                   WHERE (corpus, documento_id, version) = (%s, %s, %s) AND NOT activo""",
                identidad,
            )


def _validar_pdf(pdf: bytes, documento_id: str, titulo: str, fuente_url: str) -> int:
    try:
        fuente = urlsplit(fuente_url)
        valida = (
            fuente.scheme in {"http", "https"}
            and fuente.hostname
            and fuente.username is None
            and fuente.password is None
            and not any(c.isspace() for c in fuente_url)
        )
        if not documento_id or len(documento_id) > 200 or not titulo or not valida:
            raise ValueError
        lector = PdfReader(BytesIO(pdf), strict=True)
        if lector.is_encrypted or not lector.pages:
            raise ValueError
        return len(lector.pages)
    except Exception:
        raise PdfIngestionError("Se requiere un PDF válido, identidad, título y fuente.") from None


def _validar_paginas(paginas, total):
    if not isinstance(paginas, Sequence) or len(paginas) != total:
        raise PdfIngestionError("Páginas OCR incompletas.")
    salida = []
    for esperada, pagina in enumerate(paginas, 1):
        if not isinstance(pagina, Mapping) or set(pagina) != {
            "pagina",
            "texto",
            "requiere_revision",
        }:
            raise PdfIngestionError("Formato de página OCR inválido.")
        numero, texto, revision = (pagina[k] for k in ("pagina", "texto", "requiere_revision"))
        if (
            type(numero) is not int
            or numero != esperada
            or not isinstance(texto, str)
            or "\x00" in texto
            or type(revision) is not bool
            or (not texto.strip() and (texto or not revision))
        ):
            raise PdfIngestionError("Formato o secuencia de páginas OCR inválidos.")
        salida.append((numero, texto, revision))
    return salida


def crear_retriever() -> RecuperadorSql:
    try:
        return RecuperadorSql(os.environ["DATABASE_URL"], os.getenv("RAG_CORPUS", "piloto"))
    except (KeyError, ValueError):
        raise RagUnavailableError("Configuración documental SQL inválida.") from None

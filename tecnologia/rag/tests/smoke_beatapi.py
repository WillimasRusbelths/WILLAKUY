"""Prueba real ACOTADA del cliente y el servicio de H2 contra un proveedor chat-completions.

No es una prueba de pytest (el nombre no empieza por `test_`) y no la ejecuta la CI. Hace como
máximo una llamada por caso, sin reintentos, con fragmentos SINTÉTICOS de un retriever
controlado. NO es integración con PostgreSQL/E5, ni aceptación semántica, ni cierre de H2/H3:
solo comprueba el transporte, la validación y el servicio frente a un proveedor real.

Desde la raíz del repositorio, con la variable de sesión definida (nunca se imprime ni guarda):

    python tecnologia/rag/tests/smoke_beatapi.py

Para ejecutar solo un caso (p. ej. tras un 429 del proveedor), sin tocar informes anteriores:

    python tecnologia/rag/tests/smoke_beatapi.py --caso negativo-correo

Cada ejecución escribe un JSON NUEVO en `.artifacts/s3/henry/` (ignorado por git); un informe
existente nunca se sobrescribe. Los tests con proveedor simulado están en
`test_smoke_beatapi.py`.
"""

import argparse
import asyncio
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from willakuy_rag.llm.cliente import ClienteChatCompletions
from willakuy_rag.prompts.contexto import INSTRUCCIONES
from willakuy_rag.respuestas.errores import GeneracionError, MotivoGeneracion
from willakuy_rag.respuestas.servicio import ServicioRespuesta

RAIZ = Path(__file__).resolve().parents[3]
VARIABLE_CLAVE = "BEATAPI_API_KEY"
BASE_URL = "https://api.beatapi.io/v1"
MODELO = "glm-5.3-flash-free"
LIMITES = {"plazo_total": 20.0, "conexion": 2.0, "max_respuesta": 64 * 1024, "max_tokens": 256}

# Corpus SINTÉTICO identificado: no representa documentos ni instituciones reales.
VERSION = hashlib.sha256(b"sintetico:convocatoria-demo-h2").hexdigest()
FRAGMENTOS = [
    ("El plazo de postulación vence el 30 de noviembre de 2030.", 1),
    ("Para postular se requiere el formulario DEMO-A y una copia del diploma.", 2),
    ("La mesa de partes de demostración atiende de lunes a viernes de 9:00 a 13:00.", 3),
]
CASOS = [
    {
        "id": "positivo-formulario",
        "pregunta": "¿Qué formulario se requiere para postular?",
        "esperado": "respondida",
        "pagina_esperada": 2,
    },
    {
        "id": "negativo-correo",
        "pregunta": "¿Cuál es el correo de mesa de partes?",
        "esperado": "sin_evidencia",  # los fragmentos son distractores: ninguno trae un correo
    },
]


class RetrieverSintetico:
    """Retriever controlado: devuelve siempre los mismos fragmentos sintéticos."""

    def __init__(self):
        self.consultas = []

    async def buscar(self, consulta, limite=5):
        self.consultas.append(consulta)
        return [
            {
                "documento_id": "doc-sintetico-demo",
                "titulo": "Convocatoria sintética de demostración",
                "version": VERSION,
                "pagina": pagina,
                "texto": texto,
                "fuente_url": "https://example.org/fixtures/convocatoria-demo.pdf",
                "puntuacion": 0.5,
            }
            for texto, pagina in FRAGMENTOS[:limite]
        ]


class RecuperadorMedido:
    """Mide solo el tiempo de `buscar` (incluye una carga perezosa de E5 si aún no ocurrió)."""

    def __init__(self, recuperador):
        self._recuperador = recuperador
        self.segundos = 0.0

    async def buscar(self, consulta, limite=5):
        inicio = time.monotonic()
        try:
            return await self._recuperador.buscar(consulta, limite)
        finally:
            self.segundos += time.monotonic() - inicio


class GeneradorMedido:
    """Envuelve al cliente real para medir la llamada y conservar sus metadatos."""

    def __init__(self, cliente):
        self._cliente = cliente
        self.llamadas, self.segundos, self.metadatos, self.propuesta = 0, 0.0, {}, None

    async def generar(self, mensajes):
        self.llamadas += 1
        inicio = time.monotonic()
        try:
            salida = await self._cliente.generar(mensajes)
            self.metadatos, self.propuesta = dict(salida.metadatos), salida.propuesta
            return salida
        except GeneracionError as error:
            self.metadatos = dict(error.metadatos)
            raise
        finally:
            self.segundos = time.monotonic() - inicio


def crear_recuperador_real():
    """Recuperador REAL (E5 + PostgreSQL/pgvector) sobre el PDF SINTÉTICO de tests.

    Usa las mismas variables que las pruebas reales del proyecto: `RAG_TEST_DATABASE_URL` (una
    base propia de pruebas) y `RAG_TEST_MODEL_MANIFEST`. La base debe estar migrada hasta
    `0002_corpus_rag`, como la deja el fixture `postgres_url`. La ingesta es idempotente.
    """
    from willakuy_rag.config import Settings
    from willakuy_rag.retrieval import Retriever

    url, manifiesto = (
        os.environ.get("RAG_TEST_DATABASE_URL"),
        os.environ.get("RAG_TEST_MODEL_MANIFEST"),
    )
    if not url or not manifiesto:
        raise SystemExit(
            "Defina RAG_TEST_DATABASE_URL y RAG_TEST_MODEL_MANIFEST para --recuperador real."
        )
    fixtures = RAIZ / "tecnologia" / "rag" / "tests" / "fixtures"
    documento = json.loads((fixtures / "api.json").read_text(encoding="utf-8"))["documento"]
    retriever = Retriever(Settings(url, Path(manifiesto)))
    retriever.ingest(
        fixtures / "convocatoria-sintetica.pdf",
        document_id=documento["documento_id"],
        title=documento["titulo"],
        source_url=documento["fuente_url"],
    )
    return retriever


async def ejecutar_caso(caso, cliente, retriever=None):
    generador = GeneradorMedido(cliente)
    retriever = RecuperadorMedido(retriever or RetrieverSintetico())
    servicio = ServicioRespuesta(retriever, generador)
    registro = {"id": caso["id"], "pregunta": caso["pregunta"], "esperado": caso["esperado"]}
    inicio = time.monotonic()
    try:
        respuesta = await servicio.responder(caso["pregunta"])
        registro["resultado"] = respuesta.estado
        registro["afirmaciones"] = [
            {"texto": a.texto, "citas": list(a.citas)} for a in respuesta.afirmaciones
        ]
        registro["fuentes"] = [
            {"cita_id": f.cita_id, "documento_id": f.documento_id, "pagina": f.pagina}
            for f in respuesta.fuentes
        ]
    except GeneracionError as error:
        registro["resultado"] = "error"
        registro["motivo"] = error.motivo.value
    except Exception as error:  # cualquier otra cosa se registra solo por su tipo
        registro["resultado"] = "error_inesperado"
        registro["tipo"] = type(error).__name__
    registro["segundos_total"] = round(time.monotonic() - inicio, 3)
    registro["segundos_llamada_llm"] = round(generador.segundos, 3)
    registro["segundos_recuperacion"] = round(retriever.segundos, 3)
    registro["segundos_otros"] = round(
        max(registro["segundos_total"] - generador.segundos - retriever.segundos, 0.0), 3
    )
    registro["llamadas_al_proveedor"] = generador.llamadas
    meta = generador.metadatos
    registro["modelo_devuelto"] = meta.get("model")
    registro["finish_reason"] = meta.get("finish_reason")
    registro["tokens"] = {
        clave: int(meta[clave])
        for clave in ("prompt_tokens", "completion_tokens", "total_tokens", "reasoning_tokens")
        if clave in meta
    }
    registro["metadatos_proveedor"] = meta
    registro["propuesta_del_modelo"] = generador.propuesta
    registro["cumple_estructura_esperada"] = _cumple(caso, registro)
    registro["revision_semantica"] = "no realizada"
    return registro


def _cumple(caso, registro):
    if registro["resultado"] != caso["esperado"] or registro["llamadas_al_proveedor"] != 1:
        return False
    if caso["esperado"] == "respondida":
        return any(f["pagina"] == caso["pagina_esperada"] for f in registro["fuentes"])
    return not registro["afirmaciones"] and not registro["fuentes"]


def _git(*argumentos):
    try:
        resultado = subprocess.run(
            ["git", *argumentos], cwd=RAIZ, capture_output=True, text=True, timeout=10
        )
        return resultado.stdout.strip() if resultado.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def seleccionar(ids):
    """Casos a ejecutar, en el orden de CASOS; sin selección, todos."""
    if not ids:
        return list(CASOS)
    return [caso for caso in CASOS if caso["id"] in ids]


async def ejecutar(args, clave, transporte=None):
    """`transporte` solo lo usan los tests (httpx.MockTransport); en real es None."""
    retriever, preparacion = None, {}
    if getattr(args, "recuperador", "sintetico") == "real":
        inicio = time.monotonic()
        retriever = crear_recuperador_real()
        preparacion["construir_e_ingerir_segundos"] = round(time.monotonic() - inicio, 3)
        # Igual que el arranque del backend (S2): E5 se prepara ANTES de medir los casos, para que
        # la carga perezosa del modelo (~20 s medidos) no se mezcle con la latencia de una consulta.
        inicio = time.monotonic()
        await retriever.preparar()
        preparacion["preparar_e5_segundos"] = round(time.monotonic() - inicio, 3)
        print(f"Recuperador real preparado (fuera de la medición de los casos): {preparacion}")
    cliente = ClienteChatCompletions(
        base_url=args.base_url,
        modelo=args.modelo,
        api_key=clave,
        transporte=transporte,
        **LIMITES,
    )
    registros = []
    for indice, caso in enumerate(seleccionar(args.caso)):
        if registros and registros[-1].get("motivo") == MotivoGeneracion.PROVEEDOR_LIMITADO:
            registros.append(
                {"id": caso["id"], "resultado": "no_ejecutado", "motivo": "limite_del_proveedor"}
            )
            continue
        if indice:
            await asyncio.sleep(args.pausa)
        registro = await ejecutar_caso(caso, cliente, retriever)
        registros.append(registro)
        print(
            f"[{registro['id']}] resultado={registro['resultado']}"
            f" motivo={registro.get('motivo', '-')} finish_reason={registro['finish_reason']}"
            f" modelo={registro['modelo_devuelto']} tokens={registro['tokens']}"
            f" t_total={registro['segundos_total']}s t_llm={registro['segundos_llamada_llm']}s"
            f" estructura_ok={registro['cumple_estructura_esperada']}",
            flush=True,
        )
    return registros, preparacion


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base-url", default=BASE_URL)
    parser.add_argument("--modelo", default=MODELO)
    parser.add_argument("--pausa", type=float, default=5.0, help="segundos entre casos")
    parser.add_argument(
        "--caso",
        action="append",
        choices=[caso["id"] for caso in CASOS],
        help="ejecuta solo este caso (repetible); sin la opción se ejecutan todos",
    )
    parser.add_argument(
        "--recuperador",
        choices=("sintetico", "real"),
        default="sintetico",
        help="'real' usa E5 + PostgreSQL/pgvector con el PDF sintético de tests",
    )
    parser.add_argument("--salida", type=Path, default=None)
    args = parser.parse_args(argv)

    clave = os.environ.get(VARIABLE_CLAVE, "")
    if not clave:
        print(
            f"{VARIABLE_CLAVE} no está definida en este proceso: no se hizo ninguna llamada.\n"
            "Defínala en la sesión de la terminal (sin escribirla en archivos ni en el chat) y "
            "vuelva a ejecutar.",
            file=sys.stderr,
        )
        return 2

    inicio = datetime.now(UTC)
    registros, preparacion = asyncio.run(ejecutar(args, clave))
    import httpx

    informe = {
        "aviso": (
            "Prueba real acotada con corpus SINTÉTICO. Con recuperador 'sintetico' no es "
            "integración con PostgreSQL/E5; en ningún caso es aceptación semántica ni cierre de "
            "H2 o H3."
        ),
        "recuperador": args.recuperador,
        "preparacion_fuera_de_los_casos": preparacion,
        "medicion": (
            "segundos_total = ServicioRespuesta.responder: normalización + recuperación + "
            "evidencias + prompt + llamada al LLM + validación. Excluye proceso, construcción "
            "del recuperador, ingesta y preparación de E5 (ver "
            "preparacion_fuera_de_los_casos). segundos_recuperacion y segundos_llamada_llm se "
            "miden aparte; segundos_otros es el resto. No es la latencia de la API integrada "
            "ni aplica su plazo de 25 s."
        ),
        "fecha_utc": inicio.isoformat(timespec="seconds"),
        "commit": _git("rev-parse", "--short", "HEAD"),
        "arbol_modificado": bool(_git("status", "--porcelain")),
        "python": platform.python_version(),
        "httpx": httpx.__version__,
        "proveedor": {"base_url": args.base_url, "modelo_solicitado": args.modelo},
        "parametros": {"temperature": 0, **LIMITES},
        "sha256_instrucciones": hashlib.sha256(INSTRUCCIONES.encode()).hexdigest(),
        "reintentos_automaticos": 0,
        "casos_solicitados": args.caso or "todos",
        "casos": registros,
    }
    texto = json.dumps(informe, ensure_ascii=False, indent=2)
    if clave in texto:  # cinturón de seguridad: jamás se escribe la clave
        print("Abortado: el informe contenía la clave; no se escribió.", file=sys.stderr)
        return 3
    destino = args.salida or (
        RAIZ / ".artifacts" / "s3" / "henry" / f"smoke-beatapi-{inicio:%Y%m%dT%H%M%SZ}.json"
    )
    destino.parent.mkdir(parents=True, exist_ok=True)
    try:
        with destino.open("x", encoding="utf-8") as archivo:  # "x": nunca pisa evidencia previa
            archivo.write(texto + "\n")
    except FileExistsError:
        print(f"Abortado: {destino} ya existe y no se sobrescribe.", file=sys.stderr)
        return 4
    print(f"Informe: {destino}")
    ok = all(r.get("cumple_estructura_esperada") for r in registros)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

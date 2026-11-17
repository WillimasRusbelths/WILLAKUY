"""Preparación y comprobación explícita del proveedor LLM local (Ollama), tarea S3-I1.

Descargar el modelo es un paso operativo separado: solo ocurre con --descargar y se mide
aparte. Ninguna solicitud de WILLAKUY descarga modelos. No expone servicios ni guarda secretos.
"""

import argparse
import json
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

import httpx

ROOT = Path(__file__).resolve().parents[3]
URL_DEFECTO = "http://127.0.0.1:11434"
MODELO_DEFECTO = "qwen2.5:1.5b-instruct-q4_K_M"
HOSTS_LOCALES = {"127.0.0.1", "localhost"}
# Parámetros de referencia del diseño S3 (D1); su soporte efectivo se registra, no se supone.
OPCIONES = {"temperature": 0, "seed": 42, "num_ctx": 8192, "num_predict": 256}
ESQUEMA = {
    "type": "object",
    "properties": {"respuesta": {"type": "string"}},
    "required": ["respuesta"],
}
PREGUNTA = "En una frase, ¿qué es una cita verificable en un sistema de recuperación documental?"


class ErrorPreparacion(Exception):
    """Siempre con un mensaje seguro: sin datos internos ni credenciales."""


def exigir_local(url):
    try:
        partes = urlsplit(url)
        valido = partes.scheme == "http" and partes.hostname in HOSTS_LOCALES
    except ValueError:
        valido = False
    if not valido:
        raise ErrorPreparacion("La URL del LLM debe ser http en 127.0.0.1 o localhost.")


def leer_servidor(cliente):
    try:
        version = cliente.get("/api/version")
        version.raise_for_status()
        etiquetas = cliente.get("/api/tags")
        etiquetas.raise_for_status()
        modelos = {item["name"]: item for item in etiquetas.json()["models"]}
        return version.json()["version"], modelos
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
        raise ErrorPreparacion("Ollama no responde o devolvió datos inválidos.") from None


def preparar_modelo(cliente, modelo, *, descargar):
    _, modelos = leer_servidor(cliente)
    if modelo in modelos:
        return {"accion": "ya_preparado", "preparacion_segundos": None}
    if not descargar:
        raise ErrorPreparacion(f"Modelo {modelo} ausente; ejecute con --descargar para prepararlo.")
    inicio = time.monotonic()
    try:
        respuesta = cliente.post("/api/pull", json={"model": modelo, "stream": False}, timeout=None)
        respuesta.raise_for_status()
        completo = respuesta.json().get("status") == "success"
    except (httpx.HTTPError, ValueError, AttributeError):
        raise ErrorPreparacion("La descarga falló; repita el mismo comando.") from None
    if not completo:
        raise ErrorPreparacion("La descarga no terminó correctamente; repita el comando.")
    return {"accion": "descargado", "preparacion_segundos": round(time.monotonic() - inicio, 1)}


def verificar_digest(info, esperado):
    digest = info.get("digest")
    if esperado and digest != esperado:
        raise ErrorPreparacion("El digest del modelo no coincide con el esperado.")
    return digest


def consultar(cliente, modelo):
    cuerpo = {
        "model": modelo,
        "stream": False,
        "format": ESQUEMA,
        "options": OPCIONES,
        "messages": [{"role": "user", "content": PREGUNTA}],
    }
    inicio = time.monotonic()
    try:
        respuesta = cliente.post("/api/chat", json=cuerpo, timeout=60)
        respuesta.raise_for_status()
        datos = respuesta.json()
        contenido = datos["message"]["content"]
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        raise ErrorPreparacion("La consulta nativa falló o no respetó el esquema.") from None
    if not contenido and datos.get("done_reason") == "length":
        raise ErrorPreparacion("La consulta nativa agotó num_predict sin contenido.")
    try:
        texto = json.loads(contenido)["respuesta"]
    except (ValueError, KeyError, TypeError):
        raise ErrorPreparacion("La consulta nativa falló o no respetó el esquema.") from None
    total = time.monotonic() - inicio
    generacion = datos.get("eval_duration", 0) / 1e9
    tokens = datos.get("eval_count", 0)
    return {
        "respuesta": texto,
        "tiempo_total_s": round(total, 2),
        "carga_s": round(datos.get("load_duration", 0) / 1e9, 2),
        "tokens_prompt": datos.get("prompt_eval_count"),
        "tokens_salida": tokens,
        "tokens_por_segundo": round(tokens / generacion, 1) if generacion else None,
        "truncada": datos.get("done_reason") == "length",
    }


def recursos(cliente, modelo):
    try:
        modelos = cliente.get("/api/ps").json()["models"]
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
        return None
    for item in modelos:
        if item.get("name") == modelo:
            return {clave: item.get(clave) for clave in ("size", "size_vram", "context_length")}
    return None


def _git(*argumentos):
    try:
        resultado = subprocess.run(
            ["git", *argumentos], cwd=ROOT, capture_output=True, text=True, timeout=10
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return resultado.stdout.strip() if resultado.returncode == 0 else None


def ejecutar(url, modelo, *, descargar=False, digest_esperado=None, cliente=None):
    exigir_local(url)
    propio = cliente is None
    if propio:
        cliente = httpx.Client(base_url=url, timeout=httpx.Timeout(10, connect=2))
    try:
        preparacion = preparar_modelo(cliente, modelo, descargar=descargar)
        version, modelos = leer_servidor(cliente)
        if modelo not in modelos:
            raise ErrorPreparacion("El modelo no aparece tras la preparación.")
        info = modelos[modelo]
        digest = verificar_digest(info, digest_esperado)
        primera = consultar(cliente, modelo)
        segunda = consultar(cliente, modelo)
        uso = recursos(cliente, modelo)
    finally:
        if propio:
            cliente.close()
    return {
        "fecha_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "codigo_revision": _git("rev-parse", "HEAD"),
        "servidor": {"url": url, "version": version},
        "modelo": {"nombre": modelo, "digest": digest, "tamano_bytes": info.get("size")},
        "preparacion": preparacion,
        "opciones_solicitadas": OPCIONES,
        "consultas": {"primera": primera, "segunda": segunda},
        "salida_repetible": primera["respuesta"] == segunda["respuesta"],
        "recursos": uso,
        "contexto_efectivo_ok": bool(uso) and uso.get("context_length") == OPCIONES["num_ctx"],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--llm-url", default=URL_DEFECTO)
    parser.add_argument("--llm-model", default=MODELO_DEFECTO)
    parser.add_argument("--descargar", action="store_true", help="Prepara el modelo si falta.")
    parser.add_argument("--digest-esperado", help="Digest completo que debe tener el modelo.")
    parser.add_argument(
        "--output", type=Path, default=ROOT / ".artifacts/s3/aceptacion/llm-i1.json"
    )
    args = parser.parse_args(argv)
    try:
        informe = ejecutar(
            args.llm_url,
            args.llm_model,
            descargar=args.descargar,
            digest_esperado=args.digest_esperado,
        )
    except ErrorPreparacion as error:
        print(f"No aprobado: {error}", file=sys.stderr)
        return 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(informe, ensure_ascii=False, indent=2) + "\n", "utf-8")
    consultas = informe["consultas"]
    print(f"Servidor: Ollama {informe['servidor']['version']} en {args.llm_url}")
    print(f"Modelo: {args.llm_model} | digest {informe['modelo']['digest']}")
    print(f"Preparacion: {informe['preparacion']}")
    for nombre in ("primera", "segunda"):
        c = consultas[nombre]
        print(
            f"Consulta {nombre}: {c['tiempo_total_s']} s (carga {c['carga_s']} s), "
            f"{c['tokens_salida']} tokens, {c['tokens_por_segundo']} tok/s, "
            f"truncada={c['truncada']}"
        )
    print(f"Salida repetible (seed 42, temp 0): {informe['salida_repetible']}")
    print(
        f"Recursos: {informe['recursos']} | contexto efectivo ok: {informe['contexto_efectivo_ok']}"
    )
    print(f"Evidencia: {args.output}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print("Preparación no completada: " + type(error).__name__, file=sys.stderr)
        raise SystemExit(2)

"""Aceptación generativa separada de la CI anterior.

Esta primera parte implementa solo el preflight explícito: no ejecuta la regresión S2
ni genera respuestas. Un requisito ausente falla o bloquea; nunca se omite en silencio.
Ningún modo de este archivo cierra el Sprint 3 por sí solo.
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

import httpx

# Misma raíz que tecnologia/infra/testing.py, sin cargar psycopg en el preflight.
ROOT = Path(__file__).resolve().parents[2]
PERFIL_MODELO = "qwen3:4b-instruct-2507-q4_K_M"
LLM_URL_DEFECTO = "http://127.0.0.1:11434"
HOSTS_LOCALES = {"127.0.0.1", "localhost"}
ESTADOS = ("aprobado", "fallido", "bloqueado")
API_BACKEND = Path("tecnologia/backend/src/willakuy_backend/api.py")
BUILD_FLUTTER = Path("tecnologia/app/build/web/index.html")
SALIDA_DEFECTO = Path(".artifacts/s3/aceptacion")


def _resultado(nombre, estado, detalle, **extra):
    assert estado in ESTADOS
    return {"nombre": nombre, "estado": estado, "detalle": detalle, **extra}


def comprobar_url_local(base_url):
    """El proveedor LLM nunca debe quedar fuera de esta máquina."""
    try:
        partes = urlsplit(base_url)
        host, puerto = partes.hostname, partes.port
    except ValueError:
        host, puerto, partes = None, None, None
    if partes is None or partes.scheme != "http" or host not in HOSTS_LOCALES:
        return _resultado(
            "llm_url_local", "fallido", "La URL del LLM debe ser http en 127.0.0.1 o localhost."
        )
    return _resultado("llm_url_local", "aprobado", f"{host}:{puerto}")


def comprobar_ollama(base_url, modelo, *, cliente=None):
    """Consulta solo versión y lista de modelos; nunca descarga ni genera."""
    propio = cliente is None
    if propio:
        cliente = httpx.Client(
            base_url=base_url, timeout=httpx.Timeout(5, connect=2), trust_env=False
        )
    try:
        version = cliente.get("/api/version")
        etiquetas = cliente.get("/api/tags")
        if version.status_code != 200 or etiquetas.status_code != 200:
            return _resultado("ollama_modelo", "fallido", "Ollama respondió un estado inesperado.")
        numero = version.json().get("version")
        modelos = {item.get("name"): item for item in etiquetas.json().get("models", [])}
    except (httpx.HTTPError, ValueError, AttributeError):
        # Nunca se expone el mensaje de la excepción.
        return _resultado(
            "ollama_modelo", "fallido", "Ollama no responde o devolvió datos inválidos."
        )
    finally:
        if propio:
            cliente.close()
    if modelo not in modelos:
        return _resultado(
            "ollama_modelo",
            "fallido",
            f"Modelo {modelo} no preparado; prepárelo explícitamente con ollama pull.",
        )
    info = modelos[modelo]
    return _resultado(
        "ollama_modelo",
        "aprobado",
        f"Ollama {numero} con el modelo preparado.",
        modelo=modelo,
        digest=info.get("digest"),
        tamano_bytes=info.get("size"),
    )


def comprobar_variable(nombre, *, archivo=False, entorno=None):
    entorno = os.environ if entorno is None else entorno
    valor = entorno.get(nombre, "")
    if not valor:
        return _resultado(f"variable_{nombre}", "fallido", f"Falta configurar {nombre}.")
    if archivo and not Path(valor).is_file():
        return _resultado(
            f"variable_{nombre}", "fallido", f"{nombre} no apunta a un archivo existente."
        )
    # El valor puede contener credenciales: no se imprime.
    return _resultado(f"variable_{nombre}", "aprobado", "Configurada.")


def comprobar_build_flutter(raiz=ROOT):
    if not (Path(raiz) / BUILD_FLUTTER).is_file():
        return _resultado(
            "build_flutter_web", "fallido", "Compile Flutter web con API_BASE_URL primero."
        )
    return _resultado("build_flutter_web", "aprobado", "Build web encontrado.")


def comprobar_ruta_responder(raiz=ROOT):
    """Comprobación estática: no prueba el funcionamiento, solo que la ruta ya exista."""
    archivo = Path(raiz) / API_BACKEND
    if not archivo.is_file():
        return _resultado("ruta_responder", "fallido", "No se encontró el módulo de la API.")
    if "/responder" not in archivo.read_text(encoding="utf-8"):
        return _resultado(
            "ruta_responder",
            "bloqueado",
            "POST /api/v1/documentos/responder aún no existe en el backend (depende de J2).",
        )
    return _resultado(
        "ruta_responder", "aprobado", "Ruta declarada en el código; su funcionamiento no se asume."
    )


def ejecutar_preflight(llm_url, modelo, *, entorno=None, raiz=ROOT, cliente=None):
    comprobaciones = [comprobar_url_local(llm_url)]
    if comprobaciones[0]["estado"] == "aprobado":
        comprobaciones.append(comprobar_ollama(llm_url, modelo, cliente=cliente))
    else:
        comprobaciones.append(
            _resultado("ollama_modelo", "bloqueado", "No se consulta una URL que no es local.")
        )
    comprobaciones += [
        comprobar_variable("WILLAKUY_TEST_ADMIN_URL", entorno=entorno),
        comprobar_variable("RAG_MODEL_MANIFEST", archivo=True, entorno=entorno),
        comprobar_build_flutter(raiz),
        comprobar_ruta_responder(raiz),
    ]
    return comprobaciones


def resumir(comprobaciones):
    conteo = {estado: sum(c["estado"] == estado for c in comprobaciones) for estado in ESTADOS}
    return {"conteo": conteo, "apto": conteo["fallido"] == 0 and conteo["bloqueado"] == 0}


def _git(*argumentos):
    try:
        resultado = subprocess.run(
            ["git", *argumentos], cwd=ROOT, capture_output=True, text=True, timeout=10
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return resultado.stdout.strip() if resultado.returncode == 0 else None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modo", choices=["preflight", "controlado"], default="preflight")
    parser.add_argument(
        "--llm-url", default=os.environ.get("WILLAKUY_LLM_BASE_URL", LLM_URL_DEFECTO)
    )
    parser.add_argument("--llm-model", default=os.environ.get("WILLAKUY_LLM_MODEL", PERFIL_MODELO))
    parser.add_argument("--output", type=Path, default=ROOT / SALIDA_DEFECTO)
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    parser.add_argument("--proveedor-puerto", type=int, default=11435)
    args = parser.parse_args(argv)
    if args.modo == "controlado":
        from tecnologia.infra.acceptance_controlado import main_controlado

        return main_controlado(args)
    comprobaciones = ejecutar_preflight(args.llm_url, args.llm_model)
    informe = {
        "modo": args.modo,
        "cierra_s3": False,
        "codigo_revision": _git("rev-parse", "HEAD"),
        "working_tree_dirty": bool(_git("status", "--porcelain")),
        "llm": {"url": args.llm_url, "modelo": args.llm_model},
        "comprobaciones": comprobaciones,
        "resumen": resumir(comprobaciones),
    }
    salida = args.output.resolve()
    salida.mkdir(parents=True, exist_ok=True)
    (salida / "preflight.json").write_text(
        json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for item in comprobaciones:
        print(f"[{item['estado']}] {item['nombre']}: {item['detalle']}")
    print(
        json.dumps(
            {"modo": args.modo, "apto": informe["resumen"]["apto"], "evidencia": str(salida)},
            ensure_ascii=False,
        )
    )
    return 0 if informe["resumen"]["apto"] else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(
            "Aceptación generativa no completada: "
            + type(error).__name__
            + ". Revise requisitos locales; no se atribuye éxito.",
            file=sys.stderr,
        )
        raise SystemExit(2)

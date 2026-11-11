"""Captura EL2 con PostgreSQL temporal, E5 y Ollama local; usa solo fixtures sintéticas."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from contextlib import ExitStack
from pathlib import Path
from time import monotonic

import httpx
import psycopg
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url
from willakuy_backend.api import create_app
from willakuy_backend.config import Settings
from willakuy_rag.llm import ollama
from willakuy_rag.prompts.contexto import INSTRUCCIONES
from willakuy_rag.respuestas.adaptador import ServicioGeneracion

from tecnologia.infra.testing import ROOT, temporary_databases

from .core import digest, load_dataset

FIXTURES = ROOT / "tecnologia/rag/tests/fixtures"
PERFIL = ROOT / "tecnologia/rag/src/willakuy_rag/llm/perfil.json"


class ServicioObservado(ServicioGeneracion):
    """Registra los IDs realmente enviados por la llamada de esta prueba."""

    def __init__(self, cliente):
        super().__init__(self)
        self.cliente = cliente
        self.fuentes = {}
        self.contexto = []
        self.llamadas = 0

    async def responder(self, consulta, fuentes):
        self.fuentes = {f["cita_id"]: f for f in fuentes}
        return await super().responder(consulta, fuentes)

    async def generar(self, mensajes):
        fragmentos = json.loads(mensajes[1]["content"])["fragmentos"]
        self.contexto = [self.fuentes[f["id"]] for f in fragmentos]
        self.llamadas += 1
        return await self.cliente.generar(mensajes)


def _git(*argumentos):
    return subprocess.check_output(["git", *argumentos], cwd=ROOT, text=True).strip()


def _ejecutar(comando, entorno):
    resultado = subprocess.run(comando, cwd=ROOT, env=entorno, capture_output=True)
    if resultado.returncode:
        raise RuntimeError(f"Falló la preparación de EL2 ({comando[2]}).")


def _preparar_db(url, corpus, cargado, dataset):
    entorno = os.environ | {"DATABASE_URL": url, "RAG_CORPUS": corpus}
    _ejecutar(
        [
            sys.executable,
            "-m",
            "alembic",
            "-c",
            "tecnologia/backend/alembic.ini",
            "upgrade",
            "head",
        ],
        entorno,
    )
    if cargado:
        _ejecutar(
            [
                sys.executable,
                "-m",
                "willakuy_rag.cli",
                "ingerir",
                str(FIXTURES / "convocatoria-sintetica.pdf"),
                "--documento-id",
                dataset["documento_id"],
                "--titulo",
                "Convocatoria sintética de prueba",
                "--fuente-url",
                dataset["fuente_url"],
            ],
            entorno,
        )


def capturar(url_ollama):
    dataset, _ = load_dataset()
    perfil = json.loads(PERFIL.read_text())
    cliente = ollama.ClienteOllama(url_ollama, perfil["modelo"])
    with httpx.Client(base_url=url_ollama, trust_env=False, timeout=5) as http:
        version_ollama = http.get("/api/version").raise_for_status().json()["version"]
        modelos = http.get("/api/tags").raise_for_status().json()["models"]
    modelo = next((m for m in modelos if m["name"] == perfil["modelo"]), {})
    esperado = perfil["digest_manifiesto"].removeprefix("sha256:")
    if modelo.get("digest", "").removeprefix("sha256:") != esperado:
        raise ValueError("El digest del modelo no coincide con el perfil.")
    inicio = monotonic()
    with httpx.Client(base_url=url_ollama, trust_env=False, timeout=120) as http:
        http.post(
            "/api/chat",
            json={
                "model": perfil["modelo"],
                "messages": [],
                "keep_alive": "10m",
                "options": {
                    "num_ctx": perfil["contexto_tokens"],
                    "num_thread": perfil["hilos_cpu"],
                },
            },
        ).raise_for_status()
    carga_ollama = round((monotonic() - inicio) * 1000, 2)

    registros = []
    tiempos = {"ollama": carga_ollama}
    versiones = {}
    with temporary_databases("cargado", "vacio") as urls, ExitStack() as stack:
        for clave in ("RAG_CORPUS", "DATABASE_URL"):
            stack.callback(_restaurar_variable, clave, os.environ.get(clave))
        for estado, url in urls.items():
            inicio = monotonic()
            corpus = f"s3_el2_{estado}"
            _preparar_db(url, corpus, estado == "cargado", dataset)
            dsn = make_url(url).set(drivername="postgresql")
            with psycopg.connect(dsn.render_as_string(hide_password=False)) as db:
                versiones["postgresql"] = db.execute("SHOW server_version").fetchone()[0]
                versiones["pgvector"] = db.execute(
                    "SELECT extversion FROM pg_extension WHERE extname = 'vector'"
                ).fetchone()[0]
            os.environ.update(RAG_CORPUS=corpus, DATABASE_URL=url)
            servicio = ServicioObservado(cliente)
            app = create_app(
                Settings(
                    url, rag_factory="willakuy_rag.retrieval:crear_retriever", llm_enabled=True
                ),
                respuesta_factory=lambda: servicio,
            )
            with TestClient(app) as api:

                async def preparado():
                    await app.state.documental.tarea
                    await app.state.generacion.preparacion

                api.portal.call(preparado)
                salud = api.get("/api/v1/documentos/disponibilidad")
                salud.raise_for_status()
                tiempos[f"preparacion_{estado}"] = round((monotonic() - inicio) * 1000, 2)
                for caso in dataset["casos"]:
                    if caso["corpus"] != estado:
                        continue
                    servicio.contexto = []
                    servicio.llamadas = 0
                    inicio = monotonic()
                    r = api.post(
                        "/api/v1/documentos/responder", json={"consulta": caso["consulta"]}
                    )
                    registros.append(
                        {
                            "id": caso["id"],
                            "http_status": r.status_code,
                            "salida": r.json(),
                            "contexto": servicio.contexto,
                            "llamadas_llm": servicio.llamadas,
                            "latencia_ms": round((monotonic() - inicio) * 1000, 2),
                        }
                    )

    manifiesto_e5 = Path(os.environ["RAG_MODEL_MANIFEST"])
    return {
        "modo": "real_declarado",
        "dataset_sha256": digest(dataset),
        "metadatos": {
            "commit": _git("rev-parse", "HEAD"),
            "arbol_limpio": not _git("status", "--porcelain"),
            "perfil_sha256": hashlib.sha256(PERFIL.read_bytes()).hexdigest(),
            "prompt_sha256": hashlib.sha256(INSTRUCCIONES.encode()).hexdigest(),
            "e5_sha256": hashlib.sha256(manifiesto_e5.read_bytes()).hexdigest(),
            "corpus_sha256": dataset["version"],
            "servidor": f"Ollama {version_ollama}",
            "modelo_digest": esperado,
            "parametros": perfil,
            "versiones": versiones,
            "evidencia_entorno": "API ASGI, PostgreSQL temporal con pgvector, E5 y Ollama locales.",
            "preparacion_ms": tiempos,
        },
        "casos": registros,
    }


def _restaurar_variable(clave, anterior):
    if anterior is None:
        os.environ.pop(clave, None)
    else:
        os.environ[clave] = anterior


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--llm-url", default="http://127.0.0.1:11434")
    parser.add_argument("--salida", required=True, type=Path)
    args = parser.parse_args()
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    if args.salida.exists():
        raise FileExistsError("La captura EL2 ya existe.")
    ejecucion = capturar(args.llm_url)
    with args.salida.open("x", encoding="utf-8") as salida:
        json.dump(ejecucion, salida, ensure_ascii=False, indent=2)
        salida.write("\n")


if __name__ == "__main__":
    main()

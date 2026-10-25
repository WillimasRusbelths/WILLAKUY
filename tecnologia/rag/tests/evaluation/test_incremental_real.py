"""EL2: evidencia incremental real, descubierta por la CI existente sin omisiones."""

import json
import os
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from willakuy_rag.config import Settings
from willakuy_rag.retrieval import Retriever

from .comparar import guardar_comparacion
from .core import FIXTURES, cargar_datos, sha256

pytestmark = [pytest.mark.postgres, pytest.mark.real_model]
ROOT = Path(__file__).resolve().parents[4]


def test_evaluacion_incremental_real(postgres_url, real_encoder, pdf_path, pdf_metadata):
    """El fixture crea un esquema propio migrado; cargado/vacío usan corpus distintos."""
    manifest_path = Path(os.environ["RAG_TEST_MODEL_MANIFEST"])
    manifest = json.loads(manifest_path.read_text())
    base, doc = cargar_datos(FIXTURES / "evaluacion-s1-base.json")
    nueva, _ = cargar_datos()
    assert nueva["casos"][:18] == base["casos"]
    output = ROOT / ".artifacts/s2/evaluacion" / ("real-" + uuid4().hex[:12])
    output.mkdir(parents=True, exist_ok=True)
    settings = Settings(postgres_url, manifest_path, corpus="elio_s2_cargado")
    rag = Retriever(settings, encoder=real_encoder)
    ingestion = rag.ingest(pdf_path, **pdf_metadata)
    assert ingestion["version"] == doc["version"]
    with psycopg.connect(postgres_url) as connection:
        db_version = connection.execute("SHOW server_version").fetchone()[0]
        vector_version = connection.execute(
            "SELECT extversion FROM pg_extension WHERE extname = 'vector'"
        ).fetchone()[0]
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    metadata = {
        "corpus_version": base["corpus_version"],
        "codigo_revision": revision,
        "paquete_version": version("willakuy-rag"),
        "db_version": db_version,
        "pgvector_version": vector_version,
        "manifest_sha256": sha256(manifest_path),
        "firma_embeddings": real_encoder.signature,
        "fragmentacion": {"tokens": settings.chunk_tokens, "overlap": settings.overlap_tokens},
        "modelo": {
            "nombre": manifest["model_id"],
            "revision": manifest["revision"],
            "dimension": manifest["dimension"],
            "normalizado": manifest["normalize"],
        },
        "alcance_comparacion": "Cambio de dataset sobre el mismo código; contraste H2 pendiente",
    }
    metadata_path = output / "metadata-real.json"
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n")
    commands = []
    codes = []
    # Capturar ambas líneas base ANTES de ejecutar la nueva suite.
    for label, dataset in [("base", "evaluacion-s1-base.json"), ("nueva", "evaluacion.json")]:
        for state in ("cargado", "vacio"):
            environment = os.environ | {
                "DATABASE_URL": postgres_url,
                "RAG_MODEL_MANIFEST": str(manifest_path),
                "RAG_CORPUS": "elio_s2_" + state,
            }
            command = [
                sys.executable,
                "-m",
                "tecnologia.rag.tests.evaluation",
                "--proveedor",
                "willakuy_rag.retrieval:crear_retriever",
                "--modo",
                "real",
                "--corpus-estado",
                state,
                "--casos",
                str(FIXTURES / dataset),
                "--metadata",
                str(metadata_path),
                "--salida",
                str(output / f"{label}-real-{state}.json"),
            ]
            commands.append(command)
            process = subprocess.run(command, cwd=ROOT, env=environment, capture_output=True)
            codes.append(process.returncode)
    # No publicar stdout/stderr ni DSN; el evaluador mantiene errores sanitizados.
    (output / "ejecucion-real.json").write_text(
        json.dumps(
            {
                "codigo_revision": revision,
                "ingesta": ingestion,
                "comandos": commands,
                "codigos_salida": codes,
                "db_aislada": "esquema temporal propio; corpus cargado/vacio separados",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )
    for state in ("cargado", "vacio"):
        if all((output / f"{label}-real-{state}.json").exists() for label in ("base", "nueva")):
            guardar_comparacion(
                output / f"base-real-{state}.json",
                output / f"nueva-real-{state}.json",
                output / f"comparacion-real-{state}.json",
            )
    assert codes == [0, 0, 0, 0], "Revise reportes reales S2; error no equivale a corpus vacío"

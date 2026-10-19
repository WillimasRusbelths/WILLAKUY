"""Suite reproducible con bases nuevas; por defecto incluye el modelo real."""

import argparse
import os
import subprocess
import sys

from tecnologia.infra.testing import ROOT, temporary_databases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--without-model",
        action="store_true",
        help="Comprobación parcial explícita, no acepta RAG real.",
    )
    args = parser.parse_args()
    if not args.without_model and not os.environ.get("RAG_TEST_MODEL_MANIFEST"):
        parser.error("Defina RAG_TEST_MODEL_MANIFEST con el E5 verificado.")
    with temporary_databases("backend", "rag") as urls:
        environment = os.environ | {
            "WILLAKUY_TEST_DATABASE_URL": urls["backend"],
            "RAG_TEST_DATABASE_URL": urls["rag"],
        }
        command = [sys.executable, "-m", "pytest", "-q"]
        if args.without_model:
            print("COMPROBACIÓN PARCIAL: excluye las dos pruebas del modelo real.", flush=True)
            command += ["-m", "not real_model"]
        return subprocess.run(command, cwd=ROOT, env=environment).returncode


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(
            "No se completó la suite: "
            + type(error).__name__
            + ". Verifique servicio y configuración; no se muestran credenciales.",
            file=sys.stderr,
        )
        raise SystemExit(2)

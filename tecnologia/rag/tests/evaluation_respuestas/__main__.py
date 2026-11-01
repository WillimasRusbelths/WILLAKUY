"""CLI offline: procesa evidencia capturada; nunca fabrica una ejecución real."""

import argparse
import json
import sys
from pathlib import Path

from .core import digest, evaluate, load_dataset, markdown


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ejecucion", type=Path, required=True)
    parser.add_argument("--revisiones", type=Path, required=True)
    parser.add_argument(
        "--salida", type=Path, required=True, help="Directorio nuevo, no sobrescribe"
    )
    args = parser.parse_args(argv)
    try:
        dataset, document = load_dataset()
        run = json.loads(args.ejecucion.read_text())
        reviews = json.loads(args.revisiones.read_text())
        report = evaluate(dataset, document, run, reviews)
        args.salida.mkdir(parents=True, exist_ok=False)
        (args.salida / "reporte.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        )
        (args.salida / "reporte.md").write_text(markdown(report))
        print(f"Reporte conservado; ejecución {digest(run)}")
        if not report["suite_sin_incidencias"]:
            return 1
        return 0 if report["candidata_revision_real"] else 3
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Evaluación no completada: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

"""Genera evidencia reproducible de fallos sembrados; exclusivamente para tests."""

import argparse
import json
from pathlib import Path

from .core import digest, evaluate, load_dataset, markdown
from .test_evaluation_respuestas import seeded_run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", required=True, type=Path)
    args = parser.parse_args()
    dataset, document = load_dataset()
    run, reviews = seeded_run(dataset, document)
    # Tres fallos distintos: referencia inexistente, juicio semántico negativo,
    # abstención ante una pregunta que sí tiene respuesta.
    run["casos"][0]["salida"]["afirmaciones"][0]["citas"] = ["F5"]
    record = run["casos"][1]
    record["salida"]["afirmaciones"][0]["texto"] = "La inscripción cierra el 15 de enero de 2030."
    reviews[record["id"]]["afirmaciones"][0].update(
        respaldada=False, motivo="El pasaje indica apertura, no cierre. Juicio sembrado."
    )
    run["casos"][2]["salida"].update(estado="sin_evidencia", afirmaciones=[], fuentes=[])
    for record in run["casos"]:
        reviews[record["id"]]["registro_sha256"] = digest(record)
    report = evaluate(dataset, document, run, reviews)
    assert "cita_falsa" in report["casos"][0]["incidencias"]
    assert "afirmacion_0_sin_respaldo_revisado" in report["casos"][1]["incidencias"]
    assert "abstencion_indebida" in report["casos"][2]["incidencias"]
    assert not report["aceptacion_real"]
    args.salida.mkdir(parents=True, exist_ok=False)
    for name, value in (("ejecucion", run), ("revisiones", reviews), ("reporte", report)):
        (args.salida / f"{name}.json").write_text(
            json.dumps(value, ensure_ascii=False, indent=2) + "\n"
        )
    (args.salida / "reporte.md").write_text(markdown(report))


if __name__ == "__main__":
    main()

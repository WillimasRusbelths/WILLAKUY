"""CLI: python -m tecnologia.rag.tests.evaluation --help."""

import argparse
import asyncio
import importlib
import inspect
import json
import math
import platform
import sys
from contextlib import AsyncExitStack
from datetime import UTC, datetime
from pathlib import Path

from .core import FIXTURES, cargar_datos, evaluar, sha256


def seguro_json(value):
    """Conservar errores de forma aun cuando un proveedor devuelve NaN u objetos."""
    if value is None or type(value) in (str, bool, int):
        return value
    if type(value) is float:
        return value if math.isfinite(value) else {"valor_no_json": str(value)}
    if isinstance(value, list):
        return [seguro_json(x) for x in value]
    if isinstance(value, dict):
        return {str(k): seguro_json(v) for k, v in value.items()}
    return {"tipo_no_json": type(value).__name__}


def porcentaje(m):
    return (
        "N/A" if m["valor"] is None else f"{m['numerador']}/{m['denominador']} ({m['valor']:.1%})"
    )


def markdown(report):
    rows = [
        "# Reporte de evaluación RAG S1",
        "",
        f"**Modo: {report['modo'].upper()}**",
        "",
        report["alcance"],
        "",
        f"Fecha UTC: {report['fecha_utc']}",
        f"Proveedor: `{report['proveedor']}`",
        f"Corpus: `{report['corpus']['version']}` ({report['corpus_estado']})",
        f"PDF SHA-256: `{report['corpus']['documento_sha256']}`",
        f"Dataset SHA-256: `{report['dataset']['sha256']}`",
        "",
        "## Métricas",
        "",
        "| Medición | Resultado |",
        "|---|---|",
    ]
    for key in (
        "documento_hit_at_5",
        "pagina_hit_at_5",
        "evidencia_hit_at_5",
        "citas_validas",
        "corpus_vacio",
    ):
        rows.append(f"| {key} | {porcentaje(report['metricas'][key])} |")
    rows += [
        f"| Casos con incidencias | {report['casos_con_incidencias']} |",
        "",
        "Las consultas sin evidencia registran distractores; no hay umbral de abstención.",
        "Las tasas N/A no significan 100 %. Citas válidas no implican pertinencia.",
        "",
        "## Casos",
        "",
        "| ID | Tipo | Página top-5 | Evidencia top-5 | Resultados | Incidencias |",
        "|---|---|---|---|---|---|",
    ]

    def flag(v):
        return "N/A" if v is None else ("sí" if v else "no")

    for c in report["casos"]:
        errores = c["errores_contrato"] + [e for cita in c["citas"] for e in cita["errores"]]
        rows.append(
            f"| {c['id']} | {c['tipo']} | {flag(c['acierto_pagina_top5'])} | "
            f"{flag(c['acierto_evidencia_top5'])} | {c['cantidad_resultados']} | "
            + (", ".join(errores) or "—")
            + " |"
        )
    rows += [
        "",
        "El JSON contiene preguntas, evidencia esperada, fragmentos, citas, errores y metadatos.",
        "No evalúa generación, aprobación institucional ni ausencia de efectos internos del motor.",
        "",
    ]
    return "\n".join(rows)


def validar_metadata(metadata, mode):
    if not isinstance(metadata, dict):
        raise ValueError("Metadatos deben ser un objeto")
    if mode == "real":
        for key in ("corpus_version", "codigo_revision", "paquete_version", "db_version"):
            if not isinstance(metadata.get(key), str) or not metadata[key].strip():
                raise ValueError("Falta metadato real: " + key)
        modelo = metadata.get("modelo")
        if not isinstance(modelo, dict):
            raise ValueError("Faltan metadatos de modelo")
        for key in ("nombre", "revision"):
            if not isinstance(modelo.get(key), str) or not modelo[key].strip():
                raise ValueError("Falta modelo." + key)
        if type(modelo.get("dimension")) is not int or modelo["dimension"] <= 0:
            raise ValueError("Dimensión inválida")
        if type(modelo.get("normalizado")) is not bool:
            raise ValueError("Falta normalización del modelo")


async def ejecutar(args):
    suite, doc = cargar_datos(args.casos)
    metadata = json.loads(args.metadata.read_text(encoding="utf-8")) if args.metadata else {}
    validar_metadata(metadata, args.modo)
    modulo, sep, nombre = args.proveedor.partition(":")
    if not sep or not modulo or not nombre:
        raise ValueError("Proveedor debe ser modulo:factoria")
    factory = getattr(importlib.import_module(modulo), nombre)
    async with AsyncExitStack() as stack:
        proveedor = factory()
        if inspect.isawaitable(proveedor):
            proveedor = await proveedor
        if hasattr(proveedor, "__aenter__"):
            proveedor = await stack.enter_async_context(proveedor)
        elif hasattr(proveedor, "aclose"):
            stack.push_async_callback(proveedor.aclose)
        if not callable(getattr(proveedor, "buscar", None)):
            raise ValueError("Proveedor sin método buscar")
        if args.modo == "real" and getattr(proveedor, "evaluation_kind", None) == "doble":
            raise ValueError("No se puede etiquetar un doble como evaluación real")
        report = await evaluar(
            proveedor, suite, doc, corpus_estado=args.corpus_estado, timeout=args.timeout
        )
    import pypdf

    report.update(
        {
            "schema_version": "1.0",
            "fecha_utc": datetime.now(UTC).isoformat(),
            "modo": args.modo,
            "proveedor": args.proveedor,
            "alcance": (
                "DOBLE DE PRUEBA: verifica el evaluador. "
                "No mide el motor RAG ni usa DB/modelo reales."
                if args.modo == "doble"
                else "Ejecución del proveedor declarado real; "
                "conservar evidencia de ingesta/DB/modelo. "
                "No equivale a revisión humana."
            ),
            "entorno": {"python": platform.python_version(), "pypdf": pypdf.__version__},
            "corpus": {
                "version": metadata.get("corpus_version", suite["corpus_version"]),
                "documento_sha256": doc["version"],
                "sintetico": suite["sintetico"],
                "paginas_verificadas_con_pdf": len(doc["paginas"]),
            },
            "dataset": {"version": suite["dataset_version"], "sha256": sha256(args.casos)},
            "metadata_proveedor": metadata or {"modelo": None, "db_version": None, "tipo": "doble"},
            "comando_argumentos": sys.argv[1:],
            "limitaciones": [
                suite["limitacion"],
                "Sin umbral de abstención ni evaluación generativa",
                "Corpus de referencia completo: un PDF sintético; "
                "otro documento se informa incompatible",
                "La latencia incluye comprobación del proveedor, no es un benchmark de carga",
            ],
        }
    )
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(
        json.dumps(seguro_json(report), ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    args.salida.with_suffix(".md").write_text(markdown(report), encoding="utf-8")
    print(
        f"{args.modo.upper()}: {len(report['casos'])} casos; "
        f"{report['casos_con_incidencias']} con incidencias. {args.salida}"
    )
    return 1 if report["casos_con_incidencias"] else 0


def main():
    parser = argparse.ArgumentParser(
        description="Evaluación S1 contra buscar; los dobles no son métricas reales."
    )
    parser.add_argument(
        "--proveedor",
        required=True,
        help="Módulo importable:factoría sin argumentos (puede ser async)",
    )
    parser.add_argument("--modo", required=True, choices=["doble", "real"])
    parser.add_argument("--casos", type=Path, default=FIXTURES / "evaluacion.json")
    parser.add_argument("--corpus-estado", choices=["cargado", "vacio"], default="cargado")
    parser.add_argument(
        "--metadata", type=Path, help="JSON de corpus/paquete/DB/modelo; obligatorio en modo real"
    )
    parser.add_argument(
        "--salida", type=Path, required=True, help="Reporte .json; también escribe .md"
    )
    parser.add_argument("--timeout", type=float, default=30.0)
    args = parser.parse_args()
    if args.salida.suffix != ".json":
        parser.error("--salida debe terminar en .json")
    if args.modo == "real" and args.metadata is None:
        parser.error("modo real exige --metadata")
    try:
        return asyncio.run(ejecutar(args))
    except Exception as exc:
        print(
            "Ejecución no completada: "
            + type(exc).__name__
            + ". Comprueba PDF, metadatos y factoría; "
            "no se muestran detalles potencialmente secretos.",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

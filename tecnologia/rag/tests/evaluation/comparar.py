"""Comparación S2 por IDs compartidos; no convierte dobles en evidencia real."""

import argparse
import json
from pathlib import Path

from .core import fraccion, sha256


def resumen(casos):
    con_evidencia = [c for c in casos if c["acierto_pagina_top5"] is not None]
    citas = [cita for c in casos for cita in c["citas"]]
    vacios = [c for c in casos if c["corpus_vacio_correcto"] is not None]
    negativos = [c for c in casos if c["tipo"] == "sin_evidencia"]
    return {
        "casos": len(casos),
        **{
            name: fraccion(sum(c[key] for c in con_evidencia), len(con_evidencia))
            for name, key in [
                ("documento_hit_at_5", "acierto_documento_top5"),
                ("pagina_hit_at_5", "acierto_pagina_top5"),
                ("evidencia_hit_at_5", "acierto_evidencia_top5"),
            ]
        },
        "citas_validas": fraccion(sum(c["valida"] for c in citas), len(citas)),
        "corpus_vacio": fraccion(sum(c["corpus_vacio_correcto"] for c in vacios), len(vacios)),
        "casos_con_error_contrato": sum(bool(c["errores_contrato"]) for c in casos),
        "sin_evidencia": {
            "casos": len(negativos),
            "fragmentos_distractores": sum(c["cantidad_resultados"] for c in negativos),
            "umbral_abstencion": None,
        },
    }


def comparar(base, nueva):
    for key in ("modo", "proveedor", "corpus_estado", "top_k", "corpus"):
        if base[key] != nueva[key]:
            raise ValueError("Ejecuciones incompatibles: " + key)
    if base["modo"] == "real":
        for key in ("modelo", "manifest_sha256", "firma_embeddings", "fragmentacion"):
            left = base["metadata_proveedor"].get(key)
            right = nueva["metadata_proveedor"].get(key)
            if left is None or left != right:
                raise ValueError("Modelo/configuración real sin coincidencia verificable: " + key)
    indexed = []
    for report in (base, nueva):
        casos = {c["id"]: c for c in report["casos"]}
        if not casos or len(casos) != len(report["casos"]):
            raise ValueError("Casos vacíos o IDs duplicados")
        indexed.append(casos)
    old, new = indexed
    comunes = sorted(old.keys() & new.keys())
    if not comunes:
        raise ValueError("No hay IDs compartidos")
    for ident in comunes:
        for key in ("consulta", "tipo", "paginas_esperadas", "evidencias_esperadas"):
            if old[ident][key] != new[ident][key]:
                raise ValueError("Cambió la anotación del caso compartido " + ident)
    anadidos = sorted(new.keys() - old.keys())
    retirados = sorted(old.keys() - new.keys())
    return {
        "schema_version": "1.0",
        "modo": base["modo"],
        "corpus_estado": base["corpus_estado"],
        "corpus": base["corpus"],
        "datasets": {"base": base["dataset"], "nueva": nueva["dataset"]},
        "revisiones": {
            label: report["metadata_proveedor"].get("codigo_revision")
            for label, report in [("base", base), ("nueva", nueva)]
        },
        "ids_compartidos": comunes,
        "ids_anadidos": anadidos,
        "ids_retirados": retirados,
        "base_compartidos": resumen([old[i] for i in comunes]),
        "nueva_compartidos": resumen([new[i] for i in comunes]),
        "nueva_anadidos": resumen([new[i] for i in anadidos]),
        "limitaciones": [
            "Comparación de recuperación y citas, sin generación ni umbral de abstención.",
            "Cambiar el dataset no acredita una mejora del motor.",
            "Contraste con H2 pendiente hasta ejecutar su código integrado con servicios reales.",
        ],
    }


def guardar_comparacion(base_path, nueva_path, salida):
    base_path, nueva_path, salida = map(Path, (base_path, nueva_path, salida))
    result = comparar(json.loads(base_path.read_text()), json.loads(nueva_path.read_text()))
    result["reportes_sha256"] = {"base": sha256(base_path), "nueva": sha256(nueva_path)}
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    rows = [
        "# Comparación incremental S2",
        "",
        f"Modo: **{result['modo'].upper()}**. Corpus: `{result['corpus_estado']}`.",
        "",
        f"Dataset base: `{result['datasets']['base']['sha256']}`.",
        f"Dataset nuevo: `{result['datasets']['nueva']['sha256']}`.",
        "",
        "| Grupo | Casos | Página hit@5 | Evidencia hit@5 | Citas válidas | Vacío correcto |",
        "|---|---:|---|---|---|---|",
    ]
    for key in ("base_compartidos", "nueva_compartidos", "nueva_anadidos"):
        group = result[key]
        fractions = []
        for metric in ("pagina_hit_at_5", "evidencia_hit_at_5", "citas_validas", "corpus_vacio"):
            value = group[metric]
            fractions.append(
                f"{value['numerador']}/{value['denominador']}"
                if value["denominador"]
                else "N/A (0/0)"
            )
        rows.append(f"| {key} | {group['casos']} | " + " | ".join(fractions) + " |")
    rows += [
        "",
        "IDs añadidos: " + (", ".join(result["ids_anadidos"]) or "ninguno") + ".",
        "IDs retirados: " + (", ".join(result["ids_retirados"]) or "ninguno") + ".",
        "",
        *result["limitaciones"],
        "",
        "El JSON incluye distractores, errores, revisiones y hashes de los reportes.",
        "",
    ]
    salida.with_suffix(".md").write_text("\n".join(rows), encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--nueva", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args()
    if args.salida.suffix != ".json":
        parser.error("--salida debe terminar en .json")
    guardar_comparacion(args.base, args.nueva, args.salida)


if __name__ == "__main__":
    main()

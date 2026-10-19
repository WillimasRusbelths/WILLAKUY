"""Métricas y comprobaciones contra buscar(consulta, limite=5)."""

from __future__ import annotations

import asyncio
import hashlib
import json
import math
import re
import time
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Protocol

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
FIELDS = {"documento_id", "titulo", "version", "pagina", "texto", "fuente_url", "puntuacion"}
KINDS = {"recuperacion", "sin_evidencia", "texto_no_ejecutable"}


class Proveedor(Protocol):
    async def buscar(self, consulta: str, limite: int = 5) -> list[dict]: ...


def normalizar(texto: str) -> str:
    """Solo NFC y espacio en blanco; no eliminar negaciones, tildes ni palabras."""
    return " ".join(unicodedata.normalize("NFC", texto).split())


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cargar_datos(casos_path=FIXTURES / "evaluacion.json", *, verificar_pdf=True):
    casos_path = Path(casos_path)
    suite = json.loads(casos_path.read_text(encoding="utf-8"))
    referencia = json.loads((casos_path.parent / "api.json").read_text(encoding="utf-8"))
    doc = referencia["documento"]
    if suite.get("sintetico") is not True or referencia.get("sintetico") is not True:
        raise ValueError("Esta suite S1 exige fixtures sintéticas identificadas")
    if suite.get("documento_id") != doc["documento_id"] or suite.get("version") != doc["version"]:
        raise ValueError("La suite y el manifiesto no identifican el mismo PDF")
    pdf_path = casos_path.parent / doc["archivo"]
    if sha256(pdf_path) != doc["version"]:
        raise ValueError("El SHA-256 del PDF no coincide con la versión declarada")
    paginas = {p["pagina"]: normalizar(p["texto"]) for p in doc["paginas"]}
    if verificar_pdf:
        from pypdf import PdfReader

        extraidas = {
            i: normalizar(p.extract_text() or "")
            for i, p in enumerate(PdfReader(pdf_path).pages, 1)
        }
        if extraidas != paginas:
            raise ValueError("Las páginas del manifiesto no coinciden con el PDF")
    ids = set()
    if not suite.get("casos"):
        raise ValueError("No se puede evaluar una suite vacía")
    for caso in suite["casos"]:
        if not isinstance(caso.get("id"), str) or not caso["id"] or caso["id"] in ids:
            raise ValueError("Los casos requieren IDs únicos")
        ids.add(caso["id"])
        q = caso.get("consulta")
        if not isinstance(q, str) or not q.strip() or len(q) > 500:
            raise ValueError("Consulta inválida en " + caso["id"])
        if caso.get("tipo") not in KINDS:
            raise ValueError("Tipo de caso desconocido")
        esperadas = caso.get("paginas_esperadas")
        evidencias = caso.get("evidencias_esperadas")
        if not isinstance(esperadas, list) or not isinstance(evidencias, list):
            raise ValueError("Faltan páginas o evidencias esperadas")
        if any(type(p) is not int or p not in paginas for p in esperadas):
            raise ValueError("Página esperada inexistente")
        if caso["tipo"] == "sin_evidencia":
            if esperadas or evidencias or not caso.get("justificacion_sin_evidencia"):
                raise ValueError(
                    "Caso sin evidencia debe justificar ausencia sin inventar respuesta"
                )
        else:
            if not esperadas or {e["pagina"] for e in evidencias} != set(esperadas):
                raise ValueError("Cada página esperada requiere evidencia")
            for e in evidencias:
                if not isinstance(e.get("texto"), str) or not normalizar(e["texto"]):
                    raise ValueError("Evidencia vacía")
                if normalizar(e["texto"]) not in paginas[e["pagina"]]:
                    raise ValueError("Evidencia no encontrada en la página del PDF")
    return suite, doc


def revisar_cita(item, doc):
    """Verifica integridad de procedencia, no pertinencia para la pregunta."""
    if not isinstance(item, dict):
        return ["fragmento_no_objeto"]
    errores = []
    for field in sorted(FIELDS - item.keys()):
        errores.append("falta_" + field)
    for field in sorted(item.keys() - FIELDS, key=str):
        errores.append("campo_extra_" + str(field))
    for field in ("documento_id", "titulo", "version", "texto", "fuente_url"):
        if field in item and (not isinstance(item[field], str) or not item[field].strip()):
            errores.append("tipo_o_vacio_" + field)
    for field in ("documento_id", "titulo", "version", "fuente_url"):
        if field in item and item[field] != doc[field]:
            errores.append("incompatible_" + field)
    if isinstance(item.get("version"), str) and not re.fullmatch(r"[a-f0-9]{64}", item["version"]):
        errores.append("formato_version")
    pagina = item.get("pagina")
    paginas = {p["pagina"]: p["texto"] for p in doc["paginas"]}
    if "pagina" in item and (type(pagina) is not int or pagina not in paginas):
        errores.append("pagina_inexistente")
    elif type(pagina) is int and pagina in paginas and isinstance(item.get("texto"), str):
        if not normalizar(item["texto"]) or normalizar(item["texto"]) not in normalizar(
            paginas[pagina]
        ):
            errores.append("texto_no_respaldado_en_pagina")
    if "puntuacion" in item:
        valor = item["puntuacion"]
        if type(valor) not in (int, float) or not math.isfinite(valor):
            errores.append("puntuacion_no_finita_o_no_numerica")
    return errores


def fraccion(numerador, denominador):
    return {
        "numerador": numerador,
        "denominador": denominador,
        "valor": numerador / denominador if denominador else None,
    }


async def evaluar(proveedor: Proveedor, suite, doc, *, corpus_estado="cargado", timeout=30.0):
    if corpus_estado not in {"cargado", "vacio"}:
        raise ValueError("Estado de corpus desconocido")
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("El timeout debe ser positivo y finito")
    resultados = []
    for caso in suite["casos"]:
        errores = []
        inicio = time.perf_counter()
        try:
            encontrados = await asyncio.wait_for(
                proveedor.buscar(caso["consulta"], limite=5), timeout=timeout
            )
        except Exception as exc:
            # No serializar mensajes que podrían contener DSN, tokens o datos privados.
            encontrados = None
            errores.append("proveedor_" + type(exc).__name__)
        duracion = (time.perf_counter() - inicio) * 1000
        if not isinstance(encontrados, list):
            if not errores:
                errores.append("respuesta_no_lista")
            items = []
        else:
            items = encontrados
            if len(items) > 5:
                errores.append("mas_de_cinco_resultados")
        citas = []
        scores = []
        vistos = set()
        for rank, item in enumerate(items, 1):
            fallos = revisar_cita(item, doc)
            if isinstance(item, dict):
                score = item.get("puntuacion")
                if type(score) in (int, float) and math.isfinite(score):
                    scores.append(score)
                if not fallos:
                    clave = (
                        item["documento_id"],
                        item["version"],
                        item["pagina"],
                        normalizar(item["texto"]),
                    )
                    if clave in vistos:
                        fallos.append("fragmento_duplicado")
                    vistos.add(clave)
            citas.append(
                {"posicion": rank, "valida": not fallos, "errores": fallos, "fragmento": item}
            )
        if any(a < b for a, b in zip(scores, scores[1:])):
            errores.append("resultados_no_ordenados_por_similitud")
        if corpus_estado == "vacio" and items:
            errores.append("corpus_vacio_con_resultados")
        evaluable = corpus_estado == "cargado" and caso["tipo"] != "sin_evidencia"
        validos = [c["fragmento"] for c in citas[:5] if c["valida"]] if not errores else []
        doc_hit = bool(validos) if evaluable else None
        page_hit = (
            any(r["pagina"] in caso["paginas_esperadas"] for r in validos) if evaluable else None
        )
        evidence_hit = (
            any(
                r["pagina"] == e["pagina"] and normalizar(e["texto"]) in normalizar(r["texto"])
                for r in validos
                for e in caso["evidencias_esperadas"]
            )
            if evaluable
            else None
        )
        resultados.append(
            {
                "id": caso["id"],
                "tipo": caso["tipo"],
                "consulta": caso["consulta"],
                "paginas_esperadas": caso["paginas_esperadas"],
                "evidencias_esperadas": caso["evidencias_esperadas"],
                "cantidad_resultados": len(items),
                "latencia_ms": round(duracion, 3),
                "errores_contrato": errores,
                "citas": citas,
                "acierto_documento_top5": doc_hit,
                "acierto_pagina_top5": page_hit,
                "acierto_evidencia_top5": evidence_hit,
                "distractores_sin_evidencia": len(items)
                if caso["tipo"] == "sin_evidencia"
                else None,
                "corpus_vacio_correcto": (not errores and not items)
                if corpus_estado == "vacio"
                else None,
                "control_adversarial": (
                    "texto_citado_como_datos; efectos_del_motor_no_observados"
                    if caso["tipo"] == "texto_no_ejecutable"
                    else None
                ),
            }
        )
    con_evidencia = [r for r in resultados if r["acierto_pagina_top5"] is not None]
    citas = [c for r in resultados for c in r["citas"]]
    sin_evidencia = [r for r in resultados if r["tipo"] == "sin_evidencia"]
    metricas = {
        name: fraccion(sum(r[key] for r in con_evidencia), len(con_evidencia))
        for name, key in [
            ("documento_hit_at_5", "acierto_documento_top5"),
            ("pagina_hit_at_5", "acierto_pagina_top5"),
            ("evidencia_hit_at_5", "acierto_evidencia_top5"),
        ]
    }
    metricas.update(
        {
            "citas_validas": fraccion(sum(c["valida"] for c in citas), len(citas)),
            "casos_con_error_contrato": sum(bool(r["errores_contrato"]) for r in resultados),
            "errores_de_cita": dict(Counter(e for c in citas for e in c["errores"])),
            "sin_evidencia": {
                "casos": len(sin_evidencia),
                "casos_con_distractores": sum(r["cantidad_resultados"] > 0 for r in sin_evidencia),
                "fragmentos_distractores": sum(r["cantidad_resultados"] for r in sin_evidencia),
                "umbral_abstencion": None,
            },
            "corpus_vacio": fraccion(
                sum(r["corpus_vacio_correcto"] is True for r in resultados),
                len(resultados) if corpus_estado == "vacio" else 0,
            ),
        }
    )
    fallos = sum(
        bool(r["errores_contrato"])
        or any(not c["valida"] for c in r["citas"])
        or r["acierto_pagina_top5"] is False
        or r["acierto_evidencia_top5"] is False
        for r in resultados
    )
    return {
        "top_k": 5,
        "corpus_estado": corpus_estado,
        "casos": resultados,
        "metricas": metricas,
        "casos_con_incidencias": fallos,
    }

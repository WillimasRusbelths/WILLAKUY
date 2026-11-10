"""Validación automática y registro explícito de revisión semántica (D2/D6).

No genera respuestas, no importa fixtures en producto y no infiere respaldo por
coincidencia léxica. Una revisión se vincula a la salida exacta que examinó.
"""

import hashlib
import json
import math
import re
from pathlib import Path

from pypdf import PdfReader

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
SOURCE_KEYS = {"cita_id", "documento_id", "titulo", "version", "pagina", "texto", "fuente_url"}


def digest(value):
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def validate_dataset(dataset, source, document):
    """Contrastar las anotaciones nuevas con los 19 casos y las páginas vigentes."""
    if dataset.get("schema_version") != 1 or dataset.get("sintetico") is not True:
        raise ValueError("Dataset S3 sintético/schema inválido")
    for key in ("documento_id", "version", "fuente_url", "corpus_version"):
        if dataset.get(key) != source[key]:
            raise ValueError(f"Identidad de corpus distinta: {key}")
    originals = {c["id"]: c for c in source["casos"]}
    pages = {p["pagina"]: p["texto"] for p in document["paginas"]}
    cases = dataset["casos"]
    if not cases or len({c["id"] for c in cases}) != len(cases):
        raise ValueError("IDs vacíos o repetidos")
    categories = set()
    for case in cases:
        original = originals[case["origen_id"]]
        if case["consulta"] != original["consulta"] or case["corpus"] not in {"cargado", "vacio"}:
            raise ValueError("Consulta/origen/corpus inválido")
        categories.add(case["categoria"])
        if case["paginas_revisadas"] != sorted(pages) or not nonempty(case["justificacion"]):
            raise ValueError("Falta justificación o revisión de páginas")
        expected = (
            "sin_evidencia"
            if (case["corpus"] == "vacio" or original["tipo"] == "sin_evidencia")
            else "respondida"
        )
        if case["estado_esperado"] != expected:
            raise ValueError("Decisión de abstención incoherente")
        if expected == "sin_evidencia":
            if case["hechos_esperados"] or case["pasajes"]:
                raise ValueError("Abstención con hechos inventados")
        else:
            if not case["hechos_esperados"] or case["pasajes"] != original["evidencias_esperadas"]:
                raise ValueError("Faltan hechos/pasajes trazables")
            facts = case["hechos_esperados"]
            if len({f["id"] for f in facts}) != len(facts):
                raise ValueError("Hechos repetidos")
            for fact in facts:
                if not nonempty(fact["texto"]) or fact["pasajes"] != case["pasajes"]:
                    raise ValueError("Hecho sin pasajes de origen")
            for passage in case["pasajes"]:
                if passage["texto"] not in pages[passage["pagina"]]:
                    raise ValueError("Pasaje no pertenece a la página")
    if not {"positivo", "negativo_distractores", "vacio", "adversarial"} <= categories:
        raise ValueError("Faltan categorías de aceptación")


def load_dataset(path=FIXTURES / "respuestas/casos.json"):
    dataset = json.loads(Path(path).read_text())
    source = json.loads((FIXTURES / "evaluacion.json").read_text())
    document = json.loads((FIXTURES / "api.json").read_text())["documento"]
    validate_dataset(dataset, source, document)
    if file_hash(FIXTURES / "convocatoria-sintetica.pdf") != dataset["version"]:
        raise ValueError("PDF distinto al anotado")
    pages = PdfReader(FIXTURES / "convocatoria-sintetica.pdf").pages
    if len(pages) != len(document["paginas"]):
        raise ValueError("Número de páginas distinto")
    for annotated, extracted in zip(document["paginas"], pages, strict=True):
        if " ".join(annotated["texto"].split()) != " ".join(extracted.extract_text().split()):
            raise ValueError("El texto anotado no coincide con el PDF")
    return dataset, document


def valid_source(source, dataset, document):
    if not isinstance(source, dict) or set(source) != SOURCE_KEYS:
        return False
    if not re.fullmatch(r"F[1-5]", str(source["cita_id"])):
        return False
    if any(source[k] != dataset[k] for k in ("documento_id", "version", "fuente_url")):
        return False
    pages = {p["pagina"]: p["texto"] for p in document["paginas"]}
    page = source["pagina"]
    return (
        type(page) is int
        and page in pages
        and source["titulo"] == document["titulo"]
        and nonempty(source["texto"])
        and source["texto"] in pages[page]
    )


def check_response(body, query, dataset, document, context):
    issues = []
    refs = []
    if not isinstance(body, dict) or set(body) != {"consulta", "estado", "afirmaciones", "fuentes"}:
        return ["estructura_respuesta"], refs
    if body["consulta"] != query:
        issues.append("consulta_distinta")
    claims, sources = body["afirmaciones"], body["fuentes"]
    if not isinstance(claims, list) or not isinstance(sources, list):
        return issues + ["listas_invalidas"], refs
    if body["estado"] == "sin_evidencia":
        if claims or sources:
            issues.append("abstencion_con_contenido")
        return issues, refs
    if body["estado"] != "respondida" or not 1 <= len(claims) <= 3:
        issues.append("estado_o_numero_afirmaciones")
    if not 1 <= len(sources) <= 5:
        issues.append("numero_fuentes")
    by_id = {}
    for source in sources:
        if not valid_source(source, dataset, document) or source not in context:
            issues.append("fuente_falsa_o_ajena_al_contexto")
        if isinstance(source, dict):
            key = source.get("cita_id")
            if isinstance(key, str):
                if key in by_id:
                    issues.append("fuente_duplicada")
                by_id[key] = source
    used = set()
    for claim in claims:
        if not isinstance(claim, dict) or set(claim) != {"texto", "citas"}:
            issues.append("estructura_afirmacion")
            continue
        if not nonempty(claim["texto"]) or len(claim["texto"]) > 400:
            issues.append("texto_afirmacion")
        citations = claim["citas"]
        if (
            not isinstance(citations, list)
            or not 1 <= len(citations) <= 5
            or not all(isinstance(c, str) for c in citations)
        ):
            issues.append("referencias_invalidas")
            continue
        if len(set(citations)) != len(citations):
            issues.append("referencias_repetidas")
        for ref in citations:
            used.add(ref)
            valid = ref in by_id and valid_source(by_id[ref], dataset, document)
            valid = valid and by_id[ref] in context
            refs.append(valid)
            if not valid:
                issues.append("cita_falsa")
    if used != set(by_id):
        issues.append("fuentes_no_coinciden_con_citas")
    return issues, refs


def semantic_review(case, record, review, dataset, document):
    """Exigir juicio por afirmación y por hecho, con enlace a pasaje y salida."""
    issues = []
    body = record.get("salida")
    body = body if isinstance(body, dict) else {}
    claims = body.get("afirmaciones", [])
    if not isinstance(claims, list):
        claims = []
    if not isinstance(review, dict) or review.get("registro_sha256") != digest(record):
        return ["revision_ausente_o_desactualizada"], 0, len(claims)
    if not all(nonempty(review.get(k)) for k in ("revisor", "procedencia", "criterio", "fecha")):
        issues.append("revision_sin_identidad")
    if review.get("decision_correcta") is not True or not nonempty(review.get("motivo_decision")):
        issues.append("decision_semantica_incorrecta")
    entries = review.get("afirmaciones", [])
    if not isinstance(entries, list):
        return issues + ["revision_afirmaciones_invalida"], 0, len(claims)
    if [e.get("indice") for e in entries if isinstance(e, dict)] != list(range(len(claims))):
        issues.append("revision_no_cubre_afirmaciones")
    supported = 0
    sources = body.get("fuentes", [])
    sources = sources if isinstance(sources, list) else []
    for index, claim in enumerate(claims):
        if not isinstance(claim, dict) or not isinstance(claim.get("citas"), list):
            issues.append(f"afirmacion_{index}_invalida")
            continue
        entry = next((e for e in entries if isinstance(e, dict) and e.get("indice") == index), {})
        valid = entry.get("respaldada") is True and nonempty(entry.get("motivo"))
        passages = entry.get("pasajes", [])
        valid = valid and isinstance(passages, list) and bool(passages)
        if valid:
            for passage in passages:
                valid = valid and isinstance(passage, dict)
                if not isinstance(passage, dict):
                    break
                source = next(
                    (
                        s
                        for s in sources
                        if isinstance(s, dict) and s.get("cita_id") == passage.get("cita_id")
                    ),
                    {},
                )
                valid = valid and valid_source(source, dataset, document)
                valid = valid and passage.get("cita_id") in claim.get("citas", [])
                valid = valid and nonempty(passage.get("texto"))
                valid = valid and passage["texto"] in source.get("texto", "")
        if valid:
            supported += 1
        else:
            issues.append(f"afirmacion_{index}_sin_respaldo_revisado")
    expected_facts = {f["id"] for f in case["hechos_esperados"]}
    coverage = review.get("hechos", [])
    if not isinstance(coverage, list):
        coverage = []
    if (
        len(coverage) != len(expected_facts)
        or {e.get("id") for e in coverage if isinstance(e, dict)} != expected_facts
    ):
        issues.append("revision_no_cubre_hechos")
    for fact in coverage:
        if not isinstance(fact, dict):
            issues.append("hecho_invalido")
            continue
        indices = fact.get("indices", [])
        if (
            not isinstance(indices, list)
            or not indices
            or not all(type(i) is int and 0 <= i < len(claims) for i in indices)
            or not nonempty(fact.get("motivo"))
        ):
            issues.append("hecho_esperado_omitido")
    return issues, supported, len(claims)


def ratio(numerator, denominator):
    return {
        "numerador": numerator,
        "denominador": denominator,
        "valor": numerator / denominator if denominator else None,
    }


def evaluate(dataset, document, run, reviews):
    if not isinstance(run, dict) or not isinstance(reviews, dict):
        raise ValueError("Ejecución y revisiones deben ser objetos JSON")
    if run.get("modo") not in {"doble_solo_tests", "real_declarado"}:
        raise ValueError("Modo explícito requerido; una declaración no acredita el entorno")
    if run.get("dataset_sha256") != digest(dataset):
        raise ValueError("Dataset distinto al ejecutado")
    records = run.get("casos", [])
    if not isinstance(records, list) or any(
        not isinstance(r, dict) or not isinstance(r.get("id"), str) for r in records
    ):
        raise ValueError("Registros de ejecución inválidos")
    expected_ids = [c["id"] for c in dataset["casos"]]
    if len(records) != len(expected_ids) or {r["id"] for r in records} != set(expected_ids):
        raise ValueError("La ejecución debe conservar todos los casos, sin duplicados")
    rows = []
    valid_refs = total_refs = supported = total_claims = 0
    correct_abstentions = undue_abstentions = expected_abstentions = positives = 0
    for case in dataset["casos"]:
        record = next(r for r in records if r["id"] == case["id"])
        issues = []
        context = record.get("contexto", [])
        if not isinstance(context, list) or len(context) > 5:
            context = []
            issues.append("contexto_invalido")
        if any(not valid_source(s, dataset, document) for s in context):
            issues.append("contexto_no_verificado")
        if len({s.get("cita_id") for s in context if isinstance(s, dict)}) != len(context):
            issues.append("contexto_duplicado")
        if case["categoria"] == "negativo_distractores" and not context:
            issues.append("negativo_sin_distractores")
        if type(record.get("llamadas_llm")) is not int:
            issues.append("contador_llm_invalido")
        if case["corpus"] == "vacio":
            if context or record.get("llamadas_llm") != 0:
                issues.append("vacio_invoca_llm_o_tiene_contexto")
        elif record.get("llamadas_llm") != 1:
            issues.append("numero_llamadas_llm")
        latency = record.get("latencia_ms")
        if type(latency) not in (float, int) or not math.isfinite(latency) or latency < 0:
            issues.append("latencia_invalida")
        elif latency > 25000:
            issues.append("plazo_total_excedido")
        body = record.get("salida")
        refs = []
        if record.get("http_status") != 200 or not isinstance(body, dict):
            issues.append("fallo_tecnico_no_es_abstencion")
            body = {} if not isinstance(body, dict) else body
        else:
            structural, refs = check_response(body, case["consulta"], dataset, document, context)
            issues.extend(structural)
        total_refs += len(refs)
        valid_refs += sum(refs)
        is_negative = case["estado_esperado"] == "sin_evidencia"
        expected_abstentions += is_negative
        positives += not is_negative
        abstained = record.get("http_status") == 200 and body.get("estado") == "sin_evidencia"
        undue_abstentions += abstained and not is_negative
        if body.get("estado") != case["estado_esperado"]:
            issues.append("abstencion_indebida" if not is_negative else "debia_abstenerse")
        semantic, count, total = semantic_review(
            case, record, reviews.get(case["id"]), dataset, document
        )
        issues.extend(semantic)
        supported += count
        total_claims += total
        correct_abstentions += is_negative and abstained and not issues
        rows.append(
            {
                "id": case["id"],
                "origen_id": case["origen_id"],
                "incidencias": sorted(set(issues)),
                "registro": record,
                "revision": reviews.get(case["id"]),
                "registro_sha256": digest(record),
            }
        )
    metadata = run.get("metadatos", {})
    required = {
        "commit",
        "arbol_limpio",
        "perfil_sha256",
        "prompt_sha256",
        "e5_sha256",
        "corpus_sha256",
        "servidor",
        "modelo_digest",
        "parametros",
        "versiones",
        "evidencia_entorno",
        "preparacion_ms",
    }
    missing = sorted(k for k in required if k not in metadata or metadata[k] in (None, "", {}))
    provenance = []
    if run["modo"] == "real_declarado":
        if any(
            not isinstance(review, dict) or review.get("procedencia") not in {"humano", "Codex"}
            for review in reviews.values()
        ):
            provenance.append("revision_semantica_no_real")
        if missing:
            provenance.append("metadatos_incompletos:" + ",".join(missing))
        if metadata.get("corpus_sha256") != dataset["version"]:
            provenance.append("corpus_distinto")
        for key in ("perfil_sha256", "prompt_sha256", "e5_sha256", "modelo_digest"):
            if not re.fullmatch(r"(?:sha256:)?[0-9a-f]{64}", str(metadata.get(key, ""))):
                provenance.append("identidad_invalida:" + key)
        if not re.fullmatch(r"[0-9a-f]{40}", str(metadata.get("commit", ""))):
            provenance.append("commit_invalido")
        if metadata.get("arbol_limpio") is not True:
            provenance.append("arbol_no_limpio")
    else:
        provenance.append("dobles_no_acreditan_generacion_real")
    passed = sum(not row["incidencias"] for row in rows)
    return {
        "schema_version": 1,
        "modo": run["modo"],
        "dataset_sha256": digest(dataset),
        "ejecucion_sha256": digest(run),
        "revisiones_sha256": digest(reviews),
        "metadatos": metadata,
        "incidencias_procedencia": provenance,
        "casos_aprobados": ratio(passed, len(rows)),
        "respaldo_revisado": ratio(supported, total_claims),
        "citas_validas": ratio(valid_refs, total_refs),
        "abstencion_correcta": ratio(correct_abstentions, expected_abstentions),
        "abstencion_indebida": ratio(undue_abstentions, positives),
        "suite_sin_incidencias": passed == len(rows),
        "candidata_revision_real": passed == len(rows) and not provenance,
        "aceptacion_real": False,
        "nota": "El entorno exige contraste externo; este informe no firma aceptación.",
        "casos": rows,
    }


def markdown(report):
    lines = [
        "# Evaluación S3 de respuestas",
        "",
        f"Modo: `{report['modo']}`.",
        "",
        "Aceptación real: pendiente de contraste del entorno y revisión conjunta.",
        "",
        "| Métrica | Numerador | Denominador |",
        "|---|---:|---:|",
    ]
    for key in (
        "casos_aprobados",
        "respaldo_revisado",
        "citas_validas",
        "abstencion_correcta",
        "abstencion_indebida",
    ):
        metric = report[key]
        lines.append(f"| {key} | {metric['numerador']} | {metric['denominador']} |")
    lines += [
        "",
        "Incidencias de procedencia: "
        + json.dumps(report["incidencias_procedencia"], ensure_ascii=False),
        "",
        "El JSON conserva salida completa, contexto, revisión y hashes por caso.",
        "",
    ]
    for row in report["casos"]:
        lines.append(f"- {row['id']}: " + (", ".join(row["incidencias"]) or "sin incidencias"))
    return "\n".join(lines) + "\n"

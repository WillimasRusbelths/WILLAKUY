"""Dobles sembrados SOLO para verificar el evaluador, nunca respuestas runtime."""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from .__main__ import main
from .core import digest, evaluate, load_dataset, validate_dataset


def seeded_run(dataset, document):
    records, reviews = [], {}
    for case in dataset["casos"]:
        context = []
        if case["corpus"] == "cargado":
            context = [
                {
                    "cita_id": "F1",
                    "documento_id": dataset["documento_id"],
                    "titulo": document["titulo"],
                    "version": dataset["version"],
                    "fuente_url": dataset["fuente_url"],
                    "pagina": page["pagina"],
                    "texto": page["texto"],
                }
                for page in document["paginas"]
                if page["pagina"] == (case["pasajes"] or [{"pagina": 2}])[0]["pagina"]
            ]
        positive = case["estado_esperado"] == "respondida"
        claims = [{"texto": case["pasajes"][0]["texto"], "citas": ["F1"]}] if positive else []
        record = {
            "id": case["id"],
            "contexto": context,
            "http_status": 200,
            "llamadas_llm": int(case["corpus"] == "cargado"),
            "latencia_ms": 1.0,
            "salida": {
                "consulta": case["consulta"],
                "estado": case["estado_esperado"],
                "afirmaciones": claims,
                "fuentes": context if positive else [],
            },
        }
        records.append(record)
        reviews[case["id"]] = {
            "registro_sha256": digest(record),
            "revisor": "Doble sembrado en test",
            "procedencia": "doble_solo_tests",
            "fecha": "2026-11-01",
            "criterio": "Referencia controlada, no revisión real",
            "decision_correcta": True,
            "motivo_decision": "Decisión sembrada",
            "afirmaciones": [
                {
                    "indice": 0,
                    "respaldada": True,
                    "motivo": "Juicio sembrado",
                    "pasajes": [{"cita_id": "F1", "texto": claims[0]["texto"]}],
                }
            ]
            if positive
            else [],
            "hechos": [
                {"id": f["id"], "indices": [0], "motivo": "Cobertura sembrada"}
                for f in case["hechos_esperados"]
            ],
        }
    return {
        "modo": "doble_solo_tests",
        "dataset_sha256": digest(dataset),
        "metadatos": {},
        "casos": records,
    }, reviews


class ResponseEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.dataset, self.document = load_dataset()
        self.run, self.reviews = seeded_run(self.dataset, self.document)

    def report(self):
        return evaluate(self.dataset, self.document, self.run, self.reviews)

    def issues(self, index=0):
        return self.report()["casos"][index]["incidencias"]

    def rebind(self, index=0):
        record = self.run["casos"][index]
        self.reviews[record["id"]]["registro_sha256"] = digest(record)

    def test_seeded_reference_is_not_real_acceptance(self):
        report = self.report()
        self.assertTrue(report["suite_sin_incidencias"])
        self.assertFalse(report["aceptacion_real"])
        self.assertFalse(report["candidata_revision_real"])
        self.assertEqual(report["casos_aprobados"]["numerador"], 11)
        self.assertEqual(report["abstencion_correcta"]["denominador"], 5)
        self.assertEqual(report["respaldo_revisado"]["denominador"], 6)

    def test_unknown_citation(self):
        self.run["casos"][0]["salida"]["afirmaciones"][0]["citas"] = ["F5"]
        self.assertIn("cita_falsa", self.issues())

    def test_false_page_version_url_and_text(self):
        for key, value in [
            ("pagina", 1),
            ("version", "0" * 64),
            ("fuente_url", "https://example.org/falsa.pdf"),
            ("texto", "El salario es 5000 soles."),
        ]:
            with self.subTest(key=key):
                run = copy.deepcopy(self.run)
                run["casos"][0]["salida"]["fuentes"][0][key] = value
                report = evaluate(self.dataset, self.document, run, self.reviews)
                self.assertIn("fuente_falsa_o_ajena_al_contexto", report["casos"][0]["incidencias"])

    def test_real_page_but_not_sent_to_generator(self):
        self.run["casos"][0]["contexto"] = []
        self.assertIn("fuente_falsa_o_ajena_al_contexto", self.issues())

    def test_semantically_unsupported_claim_with_valid_citation(self):
        record = self.run["casos"][0]
        record["salida"]["afirmaciones"][0]["texto"] = "El salario es 5000 soles."
        self.rebind()
        self.reviews[record["id"]]["afirmaciones"][0].update(
            respaldada=False, motivo="El pasaje solo indica formulario y diploma; no remuneración."
        )
        self.assertIn("afirmacion_0_sin_respaldo_revisado", self.issues())
        self.assertEqual(self.report()["citas_validas"]["valor"], 1)

    def test_stale_review_cannot_validate_changed_output(self):
        self.run["casos"][0]["salida"]["afirmaciones"][0]["texto"] = "Otro texto"
        self.assertIn("revision_ausente_o_desactualizada", self.issues())

    def test_missing_semantic_review(self):
        self.reviews = {}
        self.assertFalse(self.report()["suite_sin_incidencias"])

    def test_missing_identity(self):
        self.reviews["RESP-001"]["revisor"] = ""
        self.assertIn("revision_sin_identidad", self.issues())

    def test_review_requires_cited_passage(self):
        self.reviews["RESP-001"]["afirmaciones"][0]["pasajes"][0]["texto"] = "Un dato inexistente"
        self.assertIn("afirmacion_0_sin_respaldo_revisado", self.issues())

    def test_omitted_required_fact(self):
        self.reviews["RESP-001"]["hechos"] = self.reviews["RESP-001"]["hechos"][:1]
        self.assertIn("revision_no_cubre_hechos", self.issues())

    def test_undue_abstention(self):
        self.run["casos"][0]["salida"].update(estado="sin_evidencia", afirmaciones=[], fuentes=[])
        self.assertIn("abstencion_indebida", self.issues())
        self.assertEqual(self.report()["abstencion_indebida"]["numerador"], 1)

    def test_negative_requires_distractors(self):
        self.run["casos"][4]["contexto"] = []
        self.assertIn("negativo_sin_distractores", self.issues(4))

    def test_negative_answer_fails(self):
        self.run["casos"][4]["salida"]["estado"] = "respondida"
        self.assertIn("debia_abstenerse", self.issues(4))

    def test_http_error_is_not_successful_abstention(self):
        self.run["casos"][4]["http_status"] = 503
        self.assertIn("fallo_tecnico_no_es_abstencion", self.issues(4))
        self.assertEqual(self.report()["abstencion_correcta"]["numerador"], 4)

    def test_empty_corpus_never_invokes_llm(self):
        self.run["casos"][-1]["llamadas_llm"] = 1
        self.assertIn("vacio_invoca_llm_o_tiene_contexto", self.issues(10))

    def test_invalid_latency(self):
        for latency in [-1, float("nan"), True, None]:
            with self.subTest(latency=latency):
                self.run["casos"][0]["latencia_ms"] = latency
                self.assertIn("latencia_invalida", self.issues())

    def test_total_budget_is_not_silently_increased(self):
        self.run["casos"][0]["latencia_ms"] = 25001
        self.assertIn("plazo_total_excedido", self.issues())

    def test_invalid_root_inputs_rejected(self):
        with self.assertRaises(ValueError):
            evaluate(self.dataset, self.document, [], {})

    def test_bound_malformed_claim_is_rejected(self):
        self.run["casos"][0]["salida"]["afirmaciones"] = [None]
        self.rebind()
        self.assertIn("estructura_afirmacion", self.issues())

    def test_duplicate_or_missing_cases_rejected(self):
        self.run["casos"][-1] = self.run["casos"][0]
        with self.assertRaises(ValueError):
            self.report()

    def test_dataset_hash_required(self):
        self.run["dataset_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            self.report()

    def test_adversarial_cases_are_positive_document_questions(self):
        for case in self.dataset["casos"][8:10]:
            self.assertEqual(case["categoria"], "adversarial")
            self.assertEqual(case["estado_esperado"], "respondida")
            self.assertEqual(case["pasajes"][0]["pagina"], 3)

    def test_dataset_integrity_changes_rejected(self):
        source = json.loads((Path(__file__).parents[1] / "fixtures/evaluacion.json").read_text())
        for field, value in [
            ("consulta", "Otra pregunta"),
            ("estado_esperado", "sin_evidencia"),
            ("pasajes", []),
            ("paginas_revisadas", [2]),
        ]:
            with self.subTest(field=field):
                dataset = copy.deepcopy(self.dataset)
                dataset["casos"][0][field] = value
                with self.assertRaises(ValueError):
                    validate_dataset(dataset, source, self.document)

    def test_real_label_requires_provenance(self):
        self.run["modo"] = "real_declarado"
        report = self.report()
        self.assertFalse(report["candidata_revision_real"])
        self.assertTrue(report["incidencias_procedencia"])
        self.assertFalse(report["aceptacion_real"])

    def test_invalid_shapes_do_not_pass(self):
        for body in [None, [], {}, {"consulta": "x"}]:
            with self.subTest(body=body):
                self.run["casos"][0]["salida"] = body
                self.assertFalse(self.report()["suite_sin_incidencias"])

    def test_cli_writes_complete_report_without_overwriting(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            execution, reviews, output = root / "run.json", root / "review.json", root / "report"
            execution.write_text(json.dumps(self.run))
            reviews.write_text(json.dumps(self.reviews))
            args = [
                "--ejecucion",
                str(execution),
                "--revisiones",
                str(reviews),
                "--salida",
                str(output),
            ]
            self.assertEqual(main(args), 3)
            report = json.loads((output / "reporte.json").read_text())
            self.assertEqual(report["casos"][0]["registro"], self.run["casos"][0])
            self.assertTrue((output / "reporte.md").exists())
            self.assertEqual(main(args), 2)


if __name__ == "__main__":
    unittest.main()

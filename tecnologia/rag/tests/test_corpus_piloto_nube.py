"""Integridad del lote 1.2. No ejecuta ni simula aceptación OCR/SQL/Groq."""

import hashlib
import json
import unittest
from pathlib import Path

from pypdf import PdfReader

FIXTURES = Path(__file__).parent / "fixtures/piloto-nube-12"
EVALUATION = Path(__file__).parent / "evaluation/piloto_nube_12"


class CorpusPilotoTests(unittest.TestCase):
    def test_escaneos_sin_texto_y_con_paginas_completas(self):
        inventory = json.loads((FIXTURES / "inventario.json").read_text(encoding="utf-8"))
        self.assertEqual(len(inventory["documentos"]), 4)
        self.assertTrue(inventory["sintetico"])
        for doc in inventory["documentos"]:
            with self.subTest(documento=doc["documento_id"]):
                path = FIXTURES / doc["archivo"]
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), doc["sha256"])
                pdf = PdfReader(path)
                self.assertEqual(len(pdf.pages), doc["paginas"])
                self.assertFalse(pdf.is_encrypted)
                for page in pdf.pages:
                    self.assertEqual(page.extract_text().strip(), "")
                    self.assertEqual(len(page.images), 1)
                    image = page.images[0].image
                    self.assertGreaterEqual(image.width, 1400)
                    self.assertGreaterEqual(image.height, 2000)
                self.assertTrue(doc["uso_permitido"])
                self.assertTrue(doc["fuente_url"].endswith("/" + doc["archivo"]))
        errata = inventory["documentos"][-1]
        self.assertEqual(errata["corrige_documento_id"], "pn12-cronograma")

    def test_anotaciones_y_ausencias_sobre_corpus_completo(self):
        reference = json.loads((FIXTURES / "referencia.json").read_text(encoding="utf-8"))
        pages = {}
        for doc in reference["documentos"]:
            for page in doc["paginas"]:
                text = "\n".join(page["lineas"])
                if "tabla" in page:
                    text += "\n" + "\n".join(" | ".join(r) for r in page["tabla"]["filas"])
                pages[doc["id"], page["pagina"]] = text
        suite = json.loads((EVALUATION / "casos.json").read_text(encoding="utf-8"))
        cases = suite["casos"]
        self.assertEqual(len(cases), 18)
        self.assertEqual(len({c["id"] for c in cases}), len(cases))
        self.assertEqual(sum(c["debe_abstenerse"] for c in cases), 3)
        for case in cases:
            self.assertTrue(case["consulta"])
            self.assertTrue(case["respuesta_esperada"])
            self.assertEqual(case["debe_abstenerse"], not case["evidencias"])
            if case["debe_abstenerse"]:
                reviewed = {
                    (r["documento_id"], p) for r in case["revision_ausencia"] for p in r["paginas"]
                }
                expected = {key for key in pages if key[0] in suite["fases"][case["fase"]]}
                self.assertEqual(reviewed, expected)
            for evidence in case["evidencias"]:
                self.assertIn(evidence["documento_id"], suite["fases"][case["fase"]])
                self.assertIn(
                    evidence["pasaje"], pages[evidence["documento_id"], evidence["pagina"]]
                )
        for kind in (
            "fecha",
            "identificador",
            "parafrasis",
            "tabla",
            "correccion",
            "multievidencia",
        ):
            self.assertTrue(any(c["tipo"] == kind for c in cases))
        # La corrección mantiene ambos originales; no borra ni altera el cronograma.
        self.assertIn("Adjudicación: 15 de enero de 2027.", pages["pn12-cronograma", 2])
        self.assertIn("Debe decir: Adjudicación: 18 de enero de 2027.", pages["pn12-fe-erratas", 1])


if __name__ == "__main__":
    unittest.main()

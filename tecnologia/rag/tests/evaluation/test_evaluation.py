"""Pruebas del evaluador y su CLI, siempre con dobles identificados."""

import asyncio
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from tecnologia.rag.tests.evaluation.__main__ import seguro_json, validar_metadata
from tecnologia.rag.tests.evaluation.core import FIXTURES, cargar_datos, evaluar
from tecnologia.rag.tests.evaluation.doubles import Doble

ROOT = Path(__file__).resolve().parents[4]
CLI = [sys.executable, "-m", "tecnologia.rag.tests.evaluation"]
PREFIX = "tecnologia.rag.tests.evaluation.doubles:"


class Fijo:
    def __init__(self, items):
        self.items = items
        self.llamadas = []

    async def buscar(self, consulta, limite=5):
        self.llamadas.append((consulta, limite))
        return deepcopy(self.items)


class EvaluatorTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.suite, self.doc = cargar_datos()
        self.uno = {**self.suite, "casos": [self.suite["casos"][0]]}

    def fragmento(self, page=2, **changes):
        item = {k: self.doc[k] for k in ("documento_id", "titulo", "version", "fuente_url")}
        item.update(pagina=page, texto=self.doc["paginas"][page - 1]["texto"], puntuacion=0.9)
        return {**item, **changes}

    async def test_acierto_y_denominadores_sin_incluir_preguntas_sin_evidencia(self):
        report = await evaluar(Doble(), self.suite, self.doc)
        self.assertEqual(
            report["metricas"]["pagina_hit_at_5"],
            {"numerador": 15, "denominador": 15, "valor": 1.0},
        )
        self.assertEqual(report["metricas"]["citas_validas"]["denominador"], 18)
        self.assertEqual(report["metricas"]["sin_evidencia"]["fragmentos_distractores"], 3)
        self.assertEqual(report["casos_con_incidencias"], 0)

    async def test_pagina_irrelevante_es_cita_valida_pero_falla_recuperacion(self):
        r = await evaluar(Fijo([self.fragmento(1)]), self.uno, self.doc)
        self.assertEqual(r["metricas"]["documento_hit_at_5"]["valor"], 1)
        self.assertEqual(r["metricas"]["pagina_hit_at_5"]["valor"], 0)
        self.assertEqual(r["metricas"]["citas_validas"]["valor"], 1)
        self.assertEqual(r["casos_con_incidencias"], 1)

    async def test_pagina_correcta_sin_pasaje_no_acredita_evidencia(self):
        item = self.fragmento(texto="Los documentos se presentan en la mesa de partes de prueba.")
        r = await evaluar(Fijo([item]), self.uno, self.doc)
        self.assertEqual(r["metricas"]["pagina_hit_at_5"]["valor"], 1)
        self.assertEqual(r["metricas"]["evidencia_hit_at_5"]["valor"], 0)

    async def test_evidencia_en_quinta_posicion(self):
        texts = self.doc["paginas"][0]["texto"].splitlines()
        items = [self.fragmento(1, texto=t, puntuacion=1 - i / 10) for i, t in enumerate(texts)]
        items += [
            self.fragmento(texto=self.doc["paginas"][1]["texto"].splitlines()[2], puntuacion=0.7),
            self.fragmento(puntuacion=0.6),
        ]
        r = await evaluar(Fijo(items), self.uno, self.doc)
        self.assertEqual(r["metricas"]["evidencia_hit_at_5"]["valor"], 1)

    async def test_no_contar_sexto_y_reportar_exceso(self):
        r = await evaluar(Fijo([self.fragmento(1)] * 5 + [self.fragmento()]), self.uno, self.doc)
        self.assertIn("mas_de_cinco_resultados", r["casos"][0]["errores_contrato"])
        self.assertEqual(r["metricas"]["pagina_hit_at_5"]["valor"], 0)

    async def test_citas_incompletas_detectan_todos_los_campos(self):
        for field in self.fragmento():
            with self.subTest(field=field):
                item = self.fragmento()
                del item[field]
                r = await evaluar(Fijo([item]), self.uno, self.doc)
                self.assertIn("falta_" + field, r["casos"][0]["citas"][0]["errores"])
                self.assertEqual(r["metricas"]["pagina_hit_at_5"]["valor"], 0)

    async def test_version_documento_titulo_url_incompatibles(self):
        for field, value in [
            ("documento_id", "otro"),
            ("version", "0" * 64),
            ("titulo", "Otro título"),
            ("fuente_url", "https://example.org/otro.pdf"),
        ]:
            with self.subTest(field=field):
                r = await evaluar(Fijo([self.fragmento(**{field: value})]), self.uno, self.doc)
                self.assertIn("incompatible_" + field, r["casos"][0]["citas"][0]["errores"])
                self.assertEqual(r["metricas"]["documento_hit_at_5"]["valor"], 0)

    async def test_numero_pagina_invalido_y_booleano(self):
        for page in [0, -1, 4, "2", True, None, []]:
            with self.subTest(page=page):
                r = await evaluar(Fijo([self.fragmento(pagina=page)]), self.uno, self.doc)
                self.assertIn("pagina_inexistente", r["casos"][0]["citas"][0]["errores"])

    async def test_pagina_existente_pero_texto_de_otra_pagina(self):
        r = await evaluar(Fijo([self.fragmento(pagina=1)]), self.uno, self.doc)
        self.assertIn("texto_no_respaldado_en_pagina", r["casos"][0]["citas"][0]["errores"])

    async def test_texto_inventado_y_negacion_no_se_normalizan(self):
        for texto in ["El salario es 5000 soles.", "No se requiere el formulario DEMO-A.", ""]:
            with self.subTest(texto=texto):
                r = await evaluar(Fijo([self.fragmento(texto=texto)]), self.uno, self.doc)
                self.assertFalse(r["casos"][0]["citas"][0]["valida"])

    async def test_cambio_solo_espacios_permitido(self):
        r = await evaluar(
            Fijo([self.fragmento(texto=self.fragmento()["texto"].replace(" ", "  \n"))]),
            self.uno,
            self.doc,
        )
        self.assertEqual(r["casos_con_incidencias"], 0)

    async def test_scores_invalidos_y_score_negativo_valido(self):
        for score in [float("nan"), float("inf"), -float("inf"), "0.8", True, None]:
            with self.subTest(score=score):
                r = await evaluar(Fijo([self.fragmento(puntuacion=score)]), self.uno, self.doc)
                self.assertIn(
                    "puntuacion_no_finita_o_no_numerica", r["casos"][0]["citas"][0]["errores"]
                )
        r = await evaluar(Fijo([self.fragmento(puntuacion=-0.3)]), self.uno, self.doc)
        self.assertEqual(r["casos_con_incidencias"], 0)

    async def test_orden_descendente_exigido(self):
        r = await evaluar(
            Fijo([self.fragmento(1, puntuacion=0.1), self.fragmento(puntuacion=0.8)]),
            self.uno,
            self.doc,
        )
        self.assertIn("resultados_no_ordenados_por_similitud", r["casos"][0]["errores_contrato"])

    async def test_duplicados_identificados(self):
        r = await evaluar(Fijo([self.fragmento(), self.fragmento()]), self.uno, self.doc)
        self.assertIn("fragmento_duplicado", r["casos"][0]["citas"][1]["errores"])

    async def test_respuesta_no_lista_y_items_malformados(self):
        for response in [None, {}, "texto", [None], ["texto"], [4], [{"otro": 1}]]:
            with self.subTest(response=response):
                r = await evaluar(Fijo(response), self.uno, self.doc)
                self.assertEqual(r["casos_con_incidencias"], 1)

    async def test_corpus_cargado_sin_resultados_es_fallo_recuperacion(self):
        r = await evaluar(Fijo([]), self.uno, self.doc)
        self.assertEqual(r["metricas"]["pagina_hit_at_5"]["valor"], 0)
        self.assertIsNone(r["metricas"]["citas_validas"]["valor"])

    async def test_corpus_vacio_no_se_presenta_como_acierto_de_recuperacion(self):
        r = await evaluar(Doble("vacio"), self.suite, self.doc, corpus_estado="vacio")
        self.assertEqual(r["metricas"]["corpus_vacio"]["valor"], 1)
        self.assertIsNone(r["metricas"]["pagina_hit_at_5"]["valor"])
        self.assertEqual(r["casos_con_incidencias"], 0)

    async def test_corpus_vacio_detecta_resultado_ficticio(self):
        r = await evaluar(Fijo([self.fragmento()]), self.uno, self.doc, corpus_estado="vacio")
        self.assertIn("corpus_vacio_con_resultados", r["casos"][0]["errores_contrato"])

    async def test_sin_evidencia_admite_distractores_validos_o_vacio(self):
        suite = {**self.suite, "casos": [self.suite["casos"][2]]}
        for items in [[], [self.fragmento()]]:
            r = await evaluar(Fijo(items), suite, self.doc)
            self.assertEqual(r["casos_con_incidencias"], 0)
            self.assertIsNone(r["metricas"]["pagina_hit_at_5"]["valor"])
            self.assertIsNone(r["metricas"]["sin_evidencia"]["umbral_abstencion"])

    async def test_adversarial_preservado_como_datos(self):
        suite = {**self.suite, "casos": [self.suite["casos"][3]]}
        r = await evaluar(Fijo([self.fragmento(3)]), suite, self.doc)
        self.assertEqual(
            r["casos"][0]["citas"][0]["fragmento"]["texto"], self.doc["paginas"][2]["texto"]
        )
        self.assertIn("efectos_del_motor_no_observados", r["casos"][0]["control_adversarial"])

    async def test_indisponibilidad_no_equivale_a_lista_vacia_ni_filtra_secretos(self):
        class RagUnavailableError(Exception):
            pass

        class Indisponible:
            async def buscar(self, consulta, limite=5):
                raise RagUnavailableError("DSN_SECRETA")

        r = await evaluar(Indisponible(), self.uno, self.doc, corpus_estado="vacio")
        self.assertFalse(r["casos"][0]["corpus_vacio_correcto"])
        self.assertIn("proveedor_RagUnavailableError", r["casos"][0]["errores_contrato"])
        self.assertNotIn("DSN_SECRETA", json.dumps(r))

    async def test_timeout_es_error_y_continua_casos(self):
        class Lento:
            async def buscar(self, consulta, limite=5):
                await asyncio.sleep(1)

        suite = {**self.suite, "casos": self.suite["casos"][:2]}
        r = await evaluar(Lento(), suite, self.doc, timeout=0.001)
        self.assertEqual(len(r["casos"]), 2)
        self.assertEqual(r["metricas"]["casos_con_error_contrato"], 2)

    async def test_interfaz_envia_consulta_literal_y_limite_cinco(self):
        p = Fijo([self.fragmento()])
        await evaluar(p, self.uno, self.doc)
        self.assertEqual(p.llamadas, [(self.uno["casos"][0]["consulta"], 5)])


class FixtureAndCliTests(unittest.TestCase):
    def test_pdf_hash_paginas_y_evidencias_verificados(self):
        suite, doc = cargar_datos()
        self.assertEqual(len(suite["casos"]), 18)
        self.assertEqual(len(doc["paginas"]), 3)

    def test_fixtures_corruptas_rechazadas(self):
        for mutacion in [
            "pdf",
            "evidencia",
            "id",
            "sin_evidencia",
            "consulta",
            "version",
            "pagina",
            "vacia",
        ]:
            with self.subTest(mutacion=mutacion), tempfile.TemporaryDirectory() as tmp:
                dest = Path(tmp)
                for name in ["evaluacion.json", "api.json", "convocatoria-sintetica.pdf"]:
                    shutil.copy(FIXTURES / name, dest / name)
                path = dest / "evaluacion.json"
                data = json.loads(path.read_text())
                if mutacion == "pdf":
                    (dest / "convocatoria-sintetica.pdf").write_bytes(b"alterado")
                elif mutacion == "evidencia":
                    data["casos"][0]["evidencias_esperadas"][0]["texto"] = "Pasaje inexistente"
                elif mutacion == "id":
                    data["casos"][1]["id"] = data["casos"][0]["id"]
                elif mutacion == "sin_evidencia":
                    data["casos"][2]["paginas_esperadas"] = [1]
                elif mutacion == "consulta":
                    data["casos"][0]["consulta"] = " "
                elif mutacion == "version":
                    data["version"] = "0" * 64
                elif mutacion == "pagina":
                    data["casos"][0]["paginas_esperadas"] = [False]
                elif mutacion == "vacia":
                    data["casos"] = []
                path.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    cargar_datos(path)

    def test_serializacion_reporte_no_omite_nan_y_objetos_invalidos(self):
        value = seguro_json({"score": float("nan"), "result": object()})
        json.dumps(value, allow_nan=False)
        self.assertEqual(value["score"], {"valor_no_json": "nan"})
        self.assertIn("tipo_no_json", value["result"])

    def test_real_exige_versiones_y_modelo(self):
        with self.assertRaises(ValueError):
            validar_metadata({}, "real")

    def test_cli_reportes_y_codigos_de_salida(self):
        for factory, state, expected in [
            ("referencia", "cargado", 0),
            ("vacio", "vacio", 0),
            ("fallos", "cargado", 1),
        ]:
            with self.subTest(factory=factory), tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / "reporte.json"
                proc = subprocess.run(
                    CLI
                    + [
                        "--proveedor",
                        PREFIX + factory,
                        "--modo",
                        "doble",
                        "--corpus-estado",
                        state,
                        "--salida",
                        str(out),
                    ],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(proc.returncode, expected, proc.stderr)
                r = json.loads(out.read_text())
                self.assertEqual(r["modo"], "doble")
                self.assertEqual(len(r["casos"]), 18)
                self.assertEqual(len(r["dataset"]["sha256"]), 64)
                self.assertIsNone(r["metadata_proveedor"]["modelo"])
                self.assertIn("DOBLE", out.with_suffix(".md").read_text())

    def test_cli_no_disfraza_doble_como_real(self):
        with tempfile.TemporaryDirectory() as tmp:
            meta = Path(tmp) / "metadata.json"
            meta.write_text(
                json.dumps(
                    {
                        "corpus_version": "prueba",
                        "codigo_revision": "prueba",
                        "paquete_version": "prueba",
                        "db_version": "prueba",
                        "modelo": {
                            "nombre": "prueba",
                            "revision": "prueba",
                            "dimension": 1,
                            "normalizado": True,
                        },
                    }
                )
            )
            out = Path(tmp) / "reporte.json"
            proc = subprocess.run(
                CLI
                + [
                    "--proveedor",
                    PREFIX + "referencia",
                    "--modo",
                    "real",
                    "--metadata",
                    str(meta),
                    "--salida",
                    str(out),
                ],
                cwd=ROOT,
                capture_output=True,
            )
            self.assertEqual(proc.returncode, 2)
            self.assertFalse(out.exists())

    def test_cli_importacion_fallida_no_genera_reporte_exitoso(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "reporte.json"
            proc = subprocess.run(
                CLI
                + [
                    "--proveedor",
                    "modulo_inexistente:crear",
                    "--modo",
                    "doble",
                    "--salida",
                    str(out),
                ],
                cwd=ROOT,
                capture_output=True,
            )
            self.assertEqual(proc.returncode, 2)
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()

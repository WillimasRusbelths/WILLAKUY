"""Comprobaciones HTTP de la herramienta local; no son pruebas del producto."""

import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen

from mock_api import make_server


class MockApiTests(unittest.TestCase):
    def setUp(self):
        self.server = make_server(port=0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def get(self, path, status=200):
        try:
            response = urlopen(self.base + path, timeout=3)
        except HTTPError as error:
            response = error
        with response:
            self.assertEqual(response.status, status)
            self.assertEqual(response.headers["X-Willakuy-Mode"], "mock-sintetico")
            return json.load(response)

    def test_filter_pagination_and_visibility(self):
        first = self.get("/api/v1/plazas")
        self.assertEqual(first["total"], 2)
        self.assertEqual({p["id"] for p in first["plazas"]}, {"demo-001", "demo-002"})
        self.assertNotIn("publica", first["plazas"][0])
        filtered = self.get("/api/v1/plazas?ugel=UGEL-DEMO-A")
        self.assertEqual([p["id"] for p in filtered["plazas"]], ["demo-001"])
        self.assertEqual(self.get("/api/v1/plazas?pagina=2")["plazas"], [])
        self.assertEqual(self.get("/api/v1/plazas?ugel=INEXISTENTE")["total"], 0)
        self.get("/api/v1/plazas/demo-privada", 404)
        self.get("/api/v1/plazas/no-existe", 404)
        self.assertEqual(self.get("/api/v1/plazas/demo-vencida")["estado"], "VENCIDA")

    def test_citation_matches_fixture_document(self):
        metadata = self.server.fixtures["documento"]
        result = self.get("/api/v1/documentos/buscar?q=requisitos&limite=1")
        self.assertEqual(len(result["resultados"]), 1)
        fragment = result["resultados"][0]
        self.assertEqual(fragment["pagina"], 2)
        self.assertEqual(fragment["version"], metadata["version"])
        self.assertEqual(fragment["fuente_url"], metadata["fuente_url"])
        self.assertIn(fragment["texto"], metadata["paginas"][1]["texto"])

    def test_invalid_inputs_and_missing_route(self):
        for path in ["/api/v1/plazas?pagina=0", "/api/v1/plazas?pagina=x",
                     "/api/v1/plazas?pagina=1&pagina=2",
                     "/api/v1/documentos/buscar", "/api/v1/documentos/buscar?q=%20",
                     "/api/v1/documentos/buscar?q=x&limite=6",
                     "/api/v1/documentos/buscar?q=x&limite=no",
                     "/api/v1/documentos/buscar?q=" + "x" * 501]:
            with self.subTest(path=path):
                error = self.get(path, 422)
                self.assertEqual(error["codigo"], "ENTRADA_INVALIDA")
                self.assertTrue(error["id_solicitud"])
        self.get("/api/v1/otro", 404)

    def test_empty_and_unavailable_scenarios(self):
        self.server.scenario = "empty"
        self.assertEqual(self.get("/api/v1/plazas")["total"], 0)
        self.assertEqual(self.get("/api/v1/documentos/buscar?q=x")["resultados"], [])
        self.get("/api/v1/plazas/demo-001", 404)
        self.server.scenario = "unavailable"
        for path in ["/api/v1/salud", "/api/v1/plazas",
                     "/api/v1/documentos/buscar?q=x"]:
            self.assertEqual(self.get(path, 503)["codigo"], "SERVICIO_NO_DISPONIBLE")


if __name__ == "__main__":
    unittest.main()

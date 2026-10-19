"""API de fixtures para desarrollo local; no es el backend ni ejecuta RAG."""

import argparse
import json
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "tecnologia/rag/tests/fixtures"


class MockHandler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def reply(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Expose-Headers", "X-Willakuy-Mode")
        self.send_header("X-Willakuy-Mode", "mock-sintetico")
        self.end_headers()
        self.wfile.write(body)

    def error(self, status, code, message):
        self.reply(status, {"codigo": code, "mensaje": message, "id_solicitud": str(uuid4())})

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("X-Willakuy-Mode", "mock-sintetico")
        self.send_header("Content-Length", "0")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        request = urlsplit(self.path)
        path = request.path
        query = parse_qs(request.query, keep_blank_values=True)
        routes = {
            "/api/v1/salud",
            "/api/v1/catalogos",
            "/api/v1/plazas",
            "/api/v1/documentos/buscar",
        }
        detail = path.startswith("/api/v1/plazas/")
        if path not in routes and not detail:
            return self.error(404, "NO_ENCONTRADO", "Ruta inexistente")
        if self.server.scenario == "unavailable":
            return self.error(503, "SERVICIO_NO_DISPONIBLE", "Fallo sintetico de servicio")
        if path == "/api/v1/salud":
            return self.reply(200, {"estado": "disponible"})
        if any(len(values) != 1 for values in query.values()):
            return self.error(422, "ENTRADA_INVALIDA", "Parametro repetido")
        data = self.server.fixtures
        empty = self.server.scenario == "empty"
        if path == "/api/v1/catalogos":
            ugels = sorted({p["ugel"] for p in data["plazas"] if p["publica"]})
            return self.reply(200, {"ugels": [] if empty else ugels})
        if path == "/api/v1/plazas":
            try:
                page = int(query.get("pagina", ["1"])[0])
                if page < 1:
                    raise ValueError
            except ValueError:
                return self.error(422, "ENTRADA_INVALIDA", "Pagina invalida")
            ugel = query.get("ugel", [None])[0]
            today = date.fromisoformat(data["fecha_referencia"])
            plazas = [
                p
                for p in data["plazas"]
                if p["publica"]
                and p["estado"] == "VIGENTE"
                and date.fromisoformat(p["fecha_cierre"]) >= today
                and (ugel is None or p["ugel"] == ugel)
            ]
            if empty:
                plazas = []
            start = (page - 1) * 20
            return self.reply(
                200,
                {
                    "total": len(plazas),
                    "pagina": page,
                    "tamano": 20,
                    "plazas": [self.public(p) for p in plazas[start : start + 20]],
                },
            )
        if detail:
            identifier = unquote(path.removeprefix("/api/v1/plazas/"))
            plaza = next(
                (p for p in data["plazas"] if p["id"] == identifier and p["publica"]), None
            )
            if plaza is None or empty:
                return self.error(404, "NO_ENCONTRADO", "Plaza no encontrada")
            return self.reply(200, self.public(plaza))
        q = query.get("q", [""])[0]
        try:
            limit = int(query.get("limite", ["5"])[0])
            if not 1 <= limit <= 5 or not q.strip() or len(q) > 500:
                raise ValueError
        except ValueError:
            return self.error(422, "ENTRADA_INVALIDA", "Consulta o limite invalido")
        # Respuesta fija identificada: no hace busqueda semantica ni embeddings.
        results = [] if empty else data["resultados"][:limit]
        self.reply(200, {"consulta": q, "resultados": results})

    @staticmethod
    def public(plaza):
        return {key: value for key, value in plaza.items() if key != "publica"}


def make_server(port=8010, scenario="normal"):
    if scenario not in {"normal", "empty", "unavailable"}:
        raise ValueError("Escenario desconocido")
    server = ThreadingHTTPServer(("127.0.0.1", port), MockHandler)
    server.scenario = scenario
    server.fixtures = json.loads((FIXTURES / "api.json").read_text(encoding="utf-8"))
    return server


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8010)
    parser.add_argument("--scenario", choices=["normal", "empty", "unavailable"], default="normal")
    args = parser.parse_args()
    with make_server(args.port, args.scenario) as server:
        print(
            f"MOCK SINTETICO: http://127.0.0.1:{server.server_port} "
            f"(escenario {args.scenario}; no valida DB/RAG)",
            flush=True,
        )
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

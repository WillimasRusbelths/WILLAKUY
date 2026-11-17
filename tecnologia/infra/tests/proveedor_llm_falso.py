"""Proveedor LLM falso compatible con Ollama, solo para pruebas controladas (doble)."""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CONTENIDO_INVALIDO = "esto no es json"


class _Manejador(BaseHTTPRequestHandler):
    def _responder(self, estado, cuerpo):
        datos = json.dumps(cuerpo).encode()
        try:
            self.send_response(estado)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass  # El cliente cerró la conexión, por ejemplo por plazo agotado.

    def do_GET(self):
        if self.path == "/api/version":
            self._responder(200, {"version": "falso"})
        else:
            self._responder(404, {})

    def do_POST(self):
        proveedor = self.server.proveedor
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        proveedor.registrar(self.path)
        if proveedor.modo == "lento":
            time.sleep(proveedor.demora)
        if proveedor.modo == "error_500":
            self._responder(500, {"error": "interno"})
            return
        self._responder(200, {"message": {"content": CONTENIDO_INVALIDO}, "done": True})

    def log_message(self, *argumentos):
        pass


class ProveedorFalso:
    """Modos: formato_invalido (por defecto), lento (espera `demora` s) y error_500."""

    def __init__(self, puerto=0):
        self.puerto = puerto
        self.modo = "formato_invalido"
        self.demora = 30.0
        self.solicitudes = []
        self._cerrojo = threading.Lock()
        self._servidor = None

    @property
    def url(self):
        return f"http://127.0.0.1:{self.puerto}"

    def registrar(self, ruta):
        with self._cerrojo:
            self.solicitudes.append(ruta)

    def iniciar(self):
        if self._servidor is not None:
            return
        servidor = ThreadingHTTPServer(("127.0.0.1", self.puerto), _Manejador)
        servidor.daemon_threads = True
        servidor.proveedor = self
        self.puerto = servidor.server_address[1]
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        self._servidor = servidor

    def detener(self):
        servidor, self._servidor = self._servidor, None
        if servidor is not None:
            servidor.shutdown()
            servidor.server_close()

    def __enter__(self):
        self.iniciar()
        return self

    def __exit__(self, *excepcion):
        self.detener()

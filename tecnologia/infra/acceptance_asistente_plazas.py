"""Aceptacion S4 del asistente de plazas con API, SQL y PostgreSQL temporal reales."""

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "tecnologia/backend/src/willakuy_backend"
RUTA = "/api/v1/asistente/plazas"
CSV = "tecnologia/rag/tests/fixtures/plazas-sinteticas.csv"
SALIDA_DEFECTO = ROOT / ".artifacts/s4/aceptacion"
MODULOS = ("alembic", "fastapi", "playwright", "psycopg", "uvicorn")
PATRON_DB = re.compile(r"^willakuy_[0-9a-f]{16}_test$")
CONSULTAS = {
    "catalogos": "\u00bfQu\u00e9 UGEL est\u00e1n disponibles?",
    "listar": "\u00bfQu\u00e9 plazas vigentes hay?",
    "listar_ugel": "plazas vigentes en UGEL-DEMO-A",
    "listar_vacio": "plazas vigentes en UGEL-INEXISTENTE-Z",
    "detalle": "detalle demo-001",
    "detalle_privado": "detalle demo-privada",
    "detalle_ausente": "detalle demo-inexistente",
    "no_soportada": "\u00bfC\u00f3mo postulo a una convocatoria?",
}


def resultado(nombre, estado, detalle=""):
    return {"nombre": nombre, "estado": estado, "detalle": detalle}


def exigir(condicion, mensaje):
    if not condicion:
        raise AssertionError(mensaje)


def resumir(checks):
    return bool(checks) and all(check["estado"] == "aprobado" for check in checks)


def comprobar_variable(nombre):
    if os.environ.get(nombre):
        return resultado("variable_" + nombre, "aprobado", "Configurada; el valor no se imprime.")
    return resultado("variable_" + nombre, "bloqueado", "Falta configurar " + nombre + ".")


def comprobar_modulos(modulos=MODULOS):
    faltan = [modulo for modulo in modulos if importlib.util.find_spec(modulo) is None]
    if faltan:
        detalle = "Faltan: " + ", ".join(faltan) + ". Use uv sync --locked --group acceptance."
        return resultado("dependencias_aceptacion", "bloqueado", detalle)
    return resultado("dependencias_aceptacion", "aprobado", "Disponibles.")


def comprobar_ruta(base=BACKEND):
    try:
        declarada = any(RUTA in a.read_text(encoding="utf-8") for a in base.rglob("*.py"))
    except OSError:
        declarada = False
    if declarada:
        detalle = "Ruta declarada en el codigo; su funcionamiento no se asume."
        return resultado("ruta_asistente_plazas", "aprobado", detalle)
    return resultado("ruta_asistente_plazas", "bloqueado", "La ruta no existe; falta integrar J2.")


def preflight():
    return [comprobar_variable("WILLAKUY_TEST_ADMIN_URL"), comprobar_modulos(), comprobar_ruta()]


def _consultar(cliente, consulta):
    return cliente.post(RUTA, json={"consulta": consulta})


def _cuerpo(respuesta):
    try:
        return respuesta.json()
    except ValueError:
        return {}


def correr(nombre, funcion, *args):
    try:
        funcion(*args)
    except AssertionError as error:
        return resultado(nombre, "fallido", str(error))
    except httpx.HTTPError as error:
        return resultado(nombre, "fallido", "Error de transporte: " + type(error).__name__)
    except (KeyError, TypeError, ValueError, AttributeError):
        return resultado(nombre, "fallido", "Respuesta con forma inesperada.")
    return resultado(nombre, "aprobado")


def _exito(cliente, clave, operacion):
    respuesta = _consultar(cliente, CONSULTAS[clave])
    cuerpo = _cuerpo(respuesta)
    exigir(respuesta.status_code == 200, "HTTP " + str(respuesta.status_code) + " en vez de 200.")
    exigir(cuerpo.get("estado") == "resultado", "El estado no es resultado.")
    exigir(cuerpo.get("operacion") == operacion, "La operacion no es " + operacion + ".")
    exigir(cuerpo.get("origen") == "SQL", "El origen no es SQL.")
    exigir(isinstance(cuerpo.get("datos"), dict), "Faltan los datos.")
    return cuerpo


def _ids(cuerpo):
    plazas = cuerpo["datos"].get("plazas")
    exigir(isinstance(plazas, list), "El listado no trae plazas.")
    exigir(all(isinstance(plaza, dict) for plaza in plazas), "Una plaza no es un objeto.")
    return [plaza.get("id") for plaza in plazas]


def catalogos(cliente):
    _exito(cliente, "catalogos", "catalogos")


def consulta_recortada(cliente):
    respuesta = _consultar(cliente, "  " + CONSULTAS["catalogos"] + "  ")
    exigir(_cuerpo(respuesta).get("consulta") == CONSULTAS["catalogos"], "No se recorto.")


def listar(cliente):
    cuerpo = _exito(cliente, "listar", "listar")
    exigir(isinstance(cuerpo["datos"].get("total"), int), "Falta el total.")
    exigir("demo-privada" not in _ids(cuerpo), "El listado expone una plaza privada.")


def listar_por_ugel(cliente):
    cuerpo = _exito(cliente, "listar_ugel", "listar")
    rest = cliente.get("/api/v1/plazas", params={"ugel": "UGEL-DEMO-A"})
    exigir(rest.status_code == 200, "El listado REST no responde 200.")
    propios = {plaza.get("id") for plaza in rest.json()["plazas"]}
    exigir(set(_ids(cuerpo)) <= propios, "El asistente devuelve plazas que REST no tiene.")


def listar_vacio(cliente):
    datos = _exito(cliente, "listar_vacio", "listar")["datos"]
    exigir(datos.get("total") == 0 and datos.get("plazas") == [], "El vacio no conserva total 0.")


def detalle(cliente):
    datos = _exito(cliente, "detalle", "detalle")["datos"]
    exigir(datos.get("id") == "demo-001", "El detalle no corresponde a demo-001.")


def privada_indistinguible(cliente):
    privada = _consultar(cliente, CONSULTAS["detalle_privado"])
    ausente = _consultar(cliente, CONSULTAS["detalle_ausente"])
    exigir(privada.status_code == 404 and ausente.status_code == 404, "No responde 404.")
    a, b = _cuerpo(privada), _cuerpo(ausente)
    exigir(a.get("codigo") == "NO_ENCONTRADO" == b.get("codigo"), "El codigo no es NO_ENCONTRADO.")
    exigir(a.get("mensaje") == b.get("mensaje"), "El mensaje distingue privada de inexistente.")


def no_soportada(cliente):
    respuesta = _consultar(cliente, CONSULTAS["no_soportada"])
    cuerpo = _cuerpo(respuesta)
    exigir(respuesta.status_code == 200, "HTTP " + str(respuesta.status_code) + " en vez de 200.")
    exigir(cuerpo.get("estado") == "no_soportada", "El estado no es no_soportada.")
    exigir("datos" not in cuerpo, "Una consulta no soportada devuelve datos.")


def entrada_invalida(cliente):
    envios = [
        cliente.post(RUTA, json={"consulta": ""}),
        cliente.post(RUTA, json={"consulta": "   "}),
        cliente.post(RUTA, json={"consulta": "x", "extra": 1}),
        cliente.post(RUTA, json={"consulta": 5}),
        cliente.post(RUTA, json={"consulta": "x" * 501}),
        cliente.post(RUTA, params={"x": "1"}, json={"consulta": CONSULTAS["listar"]}),
    ]
    for respuesta in envios:
        exigir(respuesta.status_code == 422, "Una entrada invalida no devuelve 422.")
        exigir(_cuerpo(respuesta).get("codigo") == "ENTRADA_INVALIDA", "El codigo no coincide.")


def herramienta_deshabilitada(cliente):
    respuesta = _consultar(cliente, CONSULTAS["listar"])
    exigir(respuesta.status_code == 503, "HTTP " + str(respuesta.status_code) + " en vez de 503.")
    codigo = _cuerpo(respuesta).get("codigo")
    exigir(codigo == "HERRAMIENTA_DESHABILITADA", "El codigo no es HERRAMIENTA_DESHABILITADA.")


def rutas_existentes_conservadas(cliente):
    exigir(cliente.get("/api/v1/salud").status_code == 200, "La salud no responde 200.")
    exigir(cliente.get("/api/v1/plazas").status_code == 200, "El listado REST no responde 200.")


def db_caida(cliente, interrumpir, url):
    with interrumpir(url):
        respuesta = _consultar(cliente, CONSULTAS["listar"])
        exigir(respuesta.status_code == 503, "Con la base caida no devuelve 503.")
        codigo = _cuerpo(respuesta).get("codigo")
        exigir(codigo == "SERVICIO_NO_DISPONIBLE", "El codigo no es SERVICIO_NO_DISPONIBLE.")
    respuesta = _consultar(cliente, CONSULTAS["listar"])
    exigir(respuesta.status_code == 200, "No se recupero tras restaurar la base.")
    exigir(_cuerpo(respuesta).get("estado") == "resultado", "La recuperacion no da resultado.")


ESCENARIOS = [
    ("catalogos_200", catalogos),
    ("consulta_recortada", consulta_recortada),
    ("listar_vigentes", listar),
    ("listar_por_ugel_coherente_con_rest", listar_por_ugel),
    ("listar_vacio_conserva_total_0", listar_vacio),
    ("detalle_publico", detalle),
    ("privada_indistinguible_de_inexistente", privada_indistinguible),
    ("no_soportada_sin_datos", no_soportada),
    ("entrada_invalida_422", entrada_invalida),
]
ESCENARIOS_DESHABILITADO = [
    ("herramienta_deshabilitada_503", herramienta_deshabilitada),
    ("rutas_existentes_conservadas", rutas_existentes_conservadas),
]


def ejecutar_escenarios(cliente, escenarios):
    return [correr(nombre, funcion, cliente) for nombre, funcion in escenarios]


def comprobar_db_eliminada(admin_url, nombre):
    if not PATRON_DB.match(nombre or ""):
        detalle = "El nombre no corresponde a una base temporal propia."
        return resultado("db_temporal_eliminada", "fallido", detalle)
    import psycopg

    dsn = admin_url.replace("postgresql+psycopg://", "postgresql://", 1)
    with psycopg.connect(dsn, autocommit=True, connect_timeout=5) as conexion:
        consulta = "SELECT 1 FROM pg_database WHERE datname = %s"
        existe = conexion.execute(consulta, (nombre,)).fetchone()
    if existe:
        return resultado("db_temporal_eliminada", "fallido", "La base temporal sigue existiendo.")
    return resultado("db_temporal_eliminada", "aprobado", nombre + " ya no existe.")


def _git(*argumentos):
    salida = subprocess.run(["git", *argumentos], cwd=ROOT, capture_output=True, text=True)
    return salida.stdout.strip()


def ejecutar(args, salida, checks):
    import psycopg

    from tecnologia.infra.acceptance import run, server
    from tecnologia.infra.testing import database_unavailable, temporary_databases

    api_url = f"http://127.0.0.1:{args.api_port}"
    entorno = os.environ.copy()
    entorno.pop("ASISTENTE_SQL_HABILITADO", None)
    admin = entorno["WILLAKUY_TEST_ADMIN_URL"]
    extra = {}
    with temporary_databases("asistente") as urls:
        url = urls["asistente"]
        nombre = url.rsplit("/", 1)[-1].split("?", 1)[0]
        entorno.update(
            {
                "DATABASE_URL": url,
                "RAG_CORPUS": "aceptacion",
                "WILLAKUY_CORS_ORIGINS": "http://127.0.0.1:8080",
                "WILLAKUY_RAG_FACTORY": "willakuy_rag.retrieval:crear_retriever",
                "WILLAKUY_ACCEPTANCE_DIR": str(salida),
                "RAG_MODEL_MANIFEST": str(salida / "modelo-no-disponible.json"),
            }
        )
        alembic = ["-m", "alembic", "-c", "tecnologia/backend/alembic.ini", "upgrade", "head"]
        run([sys.executable, *alembic], entorno)
        importador = [sys.executable, "-m", "willakuy_backend.importador", CSV]
        semilla = json.loads(run(importador, entorno, expected=1))
        aceptadas = semilla.get("aceptadas", 0)
        estado = "aprobado" if aceptadas > 0 else "fallido"
        checks.append(resultado("csv_sintetico_cargado", estado, f"Filas aceptadas: {aceptadas}."))
        with psycopg.connect(url.replace("postgresql+psycopg://", "postgresql://", 1)) as conexion:
            extra["postgres"] = conexion.execute("SHOW server_version").fetchone()[0]
        comando = [
            sys.executable,
            "-m",
            "uvicorn",
            "tecnologia.infra.tests.live_api:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(args.api_port),
        ]
        salud = api_url + "/api/v1/salud"
        with server(comando, entorno, salud, salida / "api-deshabilitada.log"):
            with httpx.Client(base_url=api_url, timeout=15) as cliente:
                checks.extend(ejecutar_escenarios(cliente, ESCENARIOS_DESHABILITADO))
        entorno["ASISTENTE_SQL_HABILITADO"] = "true"
        with server(comando, entorno, salud, salida / "api-habilitada.log"):
            with httpx.Client(base_url=api_url, timeout=15) as cliente:
                checks.extend(ejecutar_escenarios(cliente, ESCENARIOS))
                checks.append(
                    correr(
                        "db_caida_503_y_recuperacion", db_caida, cliente, database_unavailable, url
                    )
                )
    checks.append(comprobar_db_eliminada(admin, nombre))
    extra["db_temporal"] = nombre
    return extra


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=SALIDA_DEFECTO)
    parser.add_argument("--api-port", type=int, default=8000)
    args = parser.parse_args(argv)
    salida = args.output.resolve()
    salida.mkdir(parents=True, exist_ok=True)
    informe = {
        "fecha_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "codigo_revision": _git("rev-parse", "HEAD"),
        "working_tree_dirty": bool(_git("status", "--porcelain")),
        "python": sys.version.split()[0],
        "httpx": httpx.__version__,
        "cierra_s4": False,
    }
    checks = preflight()
    if resumir(checks):
        try:
            informe.update(ejecutar(args, salida, checks))
        except Exception as error:
            detalle = type(error).__name__ + ": " + str(error)[:200]
            checks.append(resultado("ejecucion", "fallido", detalle))
    informe["checks"] = checks
    informe["apto"] = resumir(checks)
    destino = salida / "resultado.json"
    destino.write_text(json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for check in checks:
        print(f"[{check['estado']}] {check['nombre']}: {check['detalle']}")
    print(json.dumps({"apto": informe["apto"], "evidencia": str(salida)}))
    return 0 if informe["apto"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

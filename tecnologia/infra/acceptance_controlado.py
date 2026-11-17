"""Modo controlado: escenarios de falla del POST /responder con un proveedor falso (doble).

Nada de lo que se ejecuta aquí es generación real y ningún resultado cierra el Sprint 3.
La API debe estar iniciada por el operador con el entorno de aceptación S2 (DB, E5 y corpus
cargados) y apuntando al proveedor falso. Contrato de estados y errores: design.md D2
(propuesto), no una implementación verificada.
"""

import json
import threading
import time

import httpx

from tecnologia.infra.acceptance_generacion import (
    ROOT,
    _git,
    _resultado,
    comprobar_ruta_responder,
    resumir,
)
from tecnologia.infra.tests.proveedor_llm_falso import ProveedorFalso

RUTA_RESPONDER = "/api/v1/documentos/responder"
PLAZO_OPERACION_S = 25
MARGEN_S = 2
PREGUNTA = "¿Qué formulario se requiere para postular?"


def _post(cliente, consulta, **opciones):
    return cliente.post(RUTA_RESPONDER, json={"consulta": consulta}, **opciones)


def _error_generacion(respuesta, estado_http, codigo):
    """Verifica la forma ErrorGeneracion de D2 sin exponer el cuerpo recibido."""
    try:
        cuerpo = respuesta.json()
    except ValueError:
        return False
    return (
        respuesta.status_code == estado_http
        and isinstance(cuerpo, dict)
        and cuerpo.get("codigo") == codigo
        and isinstance(cuerpo.get("fuentes"), list)
        and bool(cuerpo.get("id_solicitud"))
        and bool(cuerpo.get("mensaje"))
    )


def escenario_formato_invalido(nombre, cliente, proveedor):
    proveedor.modo = "formato_invalido"
    antes = len(proveedor.solicitudes)
    respuesta = _post(cliente, PREGUNTA, timeout=30)
    llamadas = len(proveedor.solicitudes) - antes
    if not _error_generacion(respuesta, 503, "GENERACION_NO_DISPONIBLE"):
        return _resultado(nombre, "fallido", "Se esperaba 503 GENERACION_NO_DISPONIBLE.")
    if llamadas != 1:
        return _resultado(
            nombre, "fallido", f"Se esperaba una sola llamada al proveedor y hubo {llamadas}."
        )
    return _resultado(nombre, "aprobado", "503 con salida inválida y una sola llamada.")


def escenario_entrada_invalida(nombre, cliente, proveedor):
    proveedor.detener()
    try:
        estados = [_post(cliente, texto, timeout=15).status_code for texto in ("   ", "x" * 501)]
    finally:
        proveedor.iniciar()
    if estados != [422, 422]:
        return _resultado(
            nombre, "fallido", f"Se esperaba 422 antes de consultar el LLM; hubo {estados}."
        )
    return _resultado(nombre, "aprobado", "422 con proveedor caído: no se invocó al LLM.")


def escenario_proveedor_caido(nombre, cliente, proveedor):
    proveedor.detener()
    try:
        respuesta = _post(cliente, PREGUNTA, timeout=30)
        salud = cliente.get("/api/v1/salud", timeout=15)
        plazas = cliente.get("/api/v1/plazas", timeout=15)
    finally:
        proveedor.iniciar()
    if not _error_generacion(respuesta, 503, "GENERACION_NO_DISPONIBLE"):
        return _resultado(nombre, "fallido", "Se esperaba 503 GENERACION_NO_DISPONIBLE.")
    if salud.status_code != 200 or plazas.status_code != 200:
        return _resultado(nombre, "fallido", "SQL o GET dejaron de responder con el LLM caído.")
    return _resultado(nombre, "aprobado", "503 con el proveedor caído; salud y plazas en 200.")


def escenario_ocupado(nombre, cliente, proveedor):
    proveedor.modo, proveedor.demora = "lento", 3.0
    primera = {}

    def enviar():
        try:
            primera["respuesta"] = _post(cliente, PREGUNTA, timeout=40)
        except httpx.HTTPError:
            primera["respuesta"] = None

    hilo = threading.Thread(target=enviar)
    hilo.start()
    time.sleep(0.5)
    try:
        segunda = _post(cliente, "¿Qué requisitos tiene la convocatoria?", timeout=15)
    finally:
        hilo.join(timeout=45)
    if not _error_generacion(segunda, 429, "GENERACION_OCUPADA") or segunda.json()["fuentes"]:
        return _resultado(nombre, "fallido", "Se esperaba 429 GENERACION_OCUPADA sin fuentes.")
    inicial = primera.get("respuesta")
    if inicial is None or inicial.status_code == 429:
        return _resultado(nombre, "fallido", "La primera solicitud debía completarse sin 429.")
    return _resultado(nombre, "aprobado", "La segunda solicitud simultánea recibió 429.")


def escenario_plazo_agotado(nombre, cliente, proveedor):
    proveedor.modo, proveedor.demora = "lento", 40.0
    inicio = time.monotonic()
    respuesta = _post(cliente, PREGUNTA, timeout=45)
    duracion = round(time.monotonic() - inicio, 1)
    if not _error_generacion(respuesta, 504, "GENERACION_AGOTADA"):
        return _resultado(nombre, "fallido", "Se esperaba 504 GENERACION_AGOTADA.")
    if duracion > PLAZO_OPERACION_S + MARGEN_S:
        return _resultado(
            nombre, "fallido", f"Tardó {duracion} s; el plazo total de operación es 25 s."
        )
    return _resultado(nombre, "aprobado", f"504 en {duracion} s.", duracion_s=duracion)


ESCENARIOS = (
    ("formato_invalido_503", escenario_formato_invalido),
    ("entrada_invalida_422_sin_invocar_llm", escenario_entrada_invalida),
    ("proveedor_caido_503_y_sql_operativo", escenario_proveedor_caido),
    ("operacion_ocupada_429", escenario_ocupado),
    ("plazo_agotado_504", escenario_plazo_agotado),
)
ESCENARIOS_BLOQUEADOS = (
    (
        "respondida_con_citas_200",
        "Requiere el contrato de propuesta y el prompt de H2 para emitir citas válidas.",
    ),
    (
        "recuperacion_del_proveedor",
        "Requiere una propuesta válida de H2 para comprobar un éxito tras el fallo.",
    ),
)


def comprobar_api(cliente):
    try:
        respuesta = cliente.get("/api/v1/salud", timeout=5)
    except httpx.HTTPError:
        return _resultado("api_disponible", "fallido", "La API no responde en --api-url.")
    if respuesta.status_code != 200:
        return _resultado("api_disponible", "fallido", "La API respondió un estado inesperado.")
    return _resultado("api_disponible", "aprobado", "La API responde.")


def _seguro(nombre, funcion, *argumentos):
    try:
        return funcion(*argumentos)
    except (httpx.HTTPError, ValueError, KeyError, TypeError, OSError):
        return _resultado(
            nombre, "fallido", "La comprobación no pudo completarse (transporte o formato)."
        )


def ejecutar_controlado(api_url, proveedor, *, raiz=ROOT, cliente=None):
    propio = cliente is None
    if propio:
        cliente = httpx.Client(base_url=api_url, timeout=httpx.Timeout(30, connect=2))
    try:
        previos = [comprobar_ruta_responder(raiz), comprobar_api(cliente)]
        listos = all(item["estado"] == "aprobado" for item in previos)
        escenarios = []
        for nombre, funcion in ESCENARIOS:
            if listos:
                escenarios.append(_seguro(nombre, funcion, nombre, cliente, proveedor))
            else:
                escenarios.append(
                    _resultado(nombre, "bloqueado", "No ejecutado: requisitos previos sin cumplir.")
                )
    finally:
        if propio:
            cliente.close()
    escenarios += [_resultado(n, "bloqueado", d) for n, d in ESCENARIOS_BLOQUEADOS]
    return previos, escenarios


def main_controlado(args):
    proveedor = ProveedorFalso(puerto=args.proveedor_puerto)
    proveedor.iniciar()
    try:
        print(f"Proveedor falso (doble) en {proveedor.url}. La API debe iniciarse con:")
        print(
            f"  WILLAKUY_LLM_ENABLED=true WILLAKUY_LLM_BASE_URL={proveedor.url} "
            f"WILLAKUY_LLM_MODEL={args.llm_model}"
        )
        previos, escenarios = ejecutar_controlado(args.api_url, proveedor)
    finally:
        proveedor.detener()
    resumen = resumir(previos + escenarios)
    informe = {
        "modo": "controlado",
        "doble": "proveedor_falso",
        "cierra_s3": False,
        "contrato": "design.md D2 (propuesto)",
        "codigo_revision": _git("rev-parse", "HEAD"),
        "working_tree_dirty": bool(_git("status", "--porcelain")),
        "api_url": args.api_url,
        "comprobaciones": previos,
        "escenarios": escenarios,
        "resumen": resumen,
    }
    salida = args.output.resolve()
    salida.mkdir(parents=True, exist_ok=True)
    (salida / "controlado.json").write_text(
        json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for item in previos + escenarios:
        print(f"[{item['estado']}] {item['nombre']}: {item['detalle']}")
    print(json.dumps({"modo": "controlado", "apto": resumen["apto"], "evidencia": str(salida)}))
    return 0 if resumen["apto"] else 1

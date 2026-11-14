"""Runner de aceptacion del asistente de plazas con una API doble (no es aceptacion real)."""

import json

import httpx

from tecnologia.infra import acceptance_asistente_plazas as aa


def api(*, habilitada=True, mensaje_privada="No encontrado."):
    plazas = [{"id": "demo-001"}]

    def error(estado, codigo, mensaje):
        cuerpo = {"codigo": codigo, "mensaje": mensaje, "id_solicitud": "req-1"}
        return httpx.Response(estado, json=cuerpo)

    def handler(request):
        ruta = request.url.path
        if ruta == "/api/v1/salud":
            return httpx.Response(200, json={"estado": "disponible"})
        if ruta == "/api/v1/plazas":
            return httpx.Response(200, json={"plazas": plazas, "total": 1})
        if ruta != aa.RUTA:
            return httpx.Response(404)
        try:
            cuerpo = json.loads(request.content)
        except ValueError:
            cuerpo = None
        valido = (
            not request.url.query
            and isinstance(cuerpo, dict)
            and set(cuerpo) == {"consulta"}
            and isinstance(cuerpo["consulta"], str)
            and 1 <= len(cuerpo["consulta"].strip()) <= 500
        )
        if not valido:
            return error(422, "ENTRADA_INVALIDA", "Revise los parametros de entrada.")
        if not habilitada:
            return error(503, "HERRAMIENTA_DESHABILITADA", "Herramienta deshabilitada.")
        consulta = cuerpo["consulta"].strip()
        base = {"consulta": consulta, "estado": "resultado", "origen": "SQL"}
        datos = {
            aa.CONSULTAS["catalogos"]: ("catalogos", {"ugeles": []}),
            aa.CONSULTAS["listar"]: ("listar", {"plazas": plazas, "total": 1}),
            aa.CONSULTAS["listar_ugel"]: ("listar", {"plazas": plazas, "total": 1}),
            aa.CONSULTAS["listar_vacio"]: ("listar", {"plazas": [], "total": 0}),
            aa.CONSULTAS["detalle"]: ("detalle", {"id": "demo-001"}),
        }
        if consulta in datos:
            operacion, contenido = datos[consulta]
            return httpx.Response(200, json=base | {"operacion": operacion, "datos": contenido})
        if consulta == aa.CONSULTAS["detalle_privado"]:
            return error(404, "NO_ENCONTRADO", mensaje_privada)
        if consulta == aa.CONSULTAS["detalle_ausente"]:
            return error(404, "NO_ENCONTRADO", "No encontrado.")
        return httpx.Response(200, json={"consulta": consulta, "estado": "no_soportada"})

    return handler


def cliente(**opciones):
    transporte = httpx.MockTransport(api(**opciones))
    return httpx.Client(base_url="http://127.0.0.1:8000", transport=transporte)


def estados(resultados):
    return {item["nombre"]: item["estado"] for item in resultados}


def test_escenarios_habilitados_aprueban_con_api_conforme():
    with cliente() as http:
        resultados = aa.ejecutar_escenarios(http, aa.ESCENARIOS)
    assert set(estados(resultados).values()) == {"aprobado"}, resultados


def test_deshabilitada_por_defecto_exige_503():
    with cliente(habilitada=False) as http:
        resultados = aa.ejecutar_escenarios(http, aa.ESCENARIOS_DESHABILITADO)
    assert set(estados(resultados).values()) == {"aprobado"}, resultados
    with cliente() as http:
        habilitada = aa.ejecutar_escenarios(http, aa.ESCENARIOS_DESHABILITADO)
    assert estados(habilitada)["herramienta_deshabilitada_503"] == "fallido"


def test_privada_distinguible_de_inexistente_es_fallo():
    with cliente(mensaje_privada="Plaza privada.") as http:
        resultados = aa.ejecutar_escenarios(http, aa.ESCENARIOS)
    assert estados(resultados)["privada_indistinguible_de_inexistente"] == "fallido"


def test_ruta_ausente_bloquea_y_presente_aprueba(tmp_path):
    assert aa.comprobar_ruta(tmp_path)["estado"] == "bloqueado"
    (tmp_path / "http.py").write_text('router.post("' + aa.RUTA + '")\n', encoding="utf-8")
    assert aa.comprobar_ruta(tmp_path)["estado"] == "aprobado"


def test_variable_no_imprime_su_valor(monkeypatch):
    monkeypatch.setenv("WILLAKUY_TEST_ADMIN_URL", "postgresql+psycopg://u:secreto@h/db")
    aprobado = aa.comprobar_variable("WILLAKUY_TEST_ADMIN_URL")
    assert aprobado["estado"] == "aprobado" and "secreto" not in json.dumps(aprobado)
    monkeypatch.delenv("WILLAKUY_TEST_ADMIN_URL")
    assert aa.comprobar_variable("WILLAKUY_TEST_ADMIN_URL")["estado"] == "bloqueado"


def test_resumen_solo_apto_si_todo_aprueba():
    assert aa.resumir([aa.resultado("a", "aprobado")]) is True
    assert aa.resumir([aa.resultado("a", "aprobado"), aa.resultado("b", "bloqueado")]) is False
    assert aa.resumir([]) is False


def test_base_con_nombre_ajeno_se_rechaza():
    ajena = aa.comprobar_db_eliminada("postgresql+psycopg://x/y", "produccion")
    assert ajena["estado"] == "fallido"

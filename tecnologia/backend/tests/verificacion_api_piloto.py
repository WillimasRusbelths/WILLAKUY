"""Comprobaciones HTTP reutilizables durante la aceptación del piloto de S7."""

from httpx import Client


def verificar_salud_y_cors(
    cliente: Client, *, origen_web: str, origen_ajeno: str, documento_disponible: bool
) -> dict:
    if not origen_web or not origen_ajeno or origen_web == origen_ajeno:
        raise ValueError("Indique dos orígenes web distintos.")

    reporte = {}
    for nombre, ruta, estado in (
        ("sql", "/api/v1/salud", 200),
        ("documental", "/api/v1/documentos/disponibilidad", 200 if documento_disponible else 503),
    ):
        origenes = {}
        for etiqueta, origen, esperado in (
            ("configurado", origen_web, origen_web),
            ("ajeno", origen_ajeno, None),
        ):
            respuesta = cliente.get(ruta, headers={"Origin": origen})
            permitido = respuesta.headers.get("Access-Control-Allow-Origin")
            if respuesta.status_code != estado or permitido != esperado:
                raise ValueError(
                    f"{nombre} con origen {etiqueta}: HTTP {respuesta.status_code}; "
                    "el estado o la cabecera CORS difieren de lo esperado."
                )
            cuerpo = respuesta.json()
            if estado == 200 and cuerpo != {"estado": "disponible"}:
                raise ValueError(f"{nombre}: respuesta de disponibilidad incompatible.")
            if estado == 503 and cuerpo.get("codigo") != "SERVICIO_NO_DISPONIBLE":
                raise ValueError(f"{nombre}: código de indisponibilidad incompatible.")
            origenes[etiqueta] = {"http": respuesta.status_code, "cors": permitido}
        reporte[nombre] = origenes
    return reporte


def verificar_plaza_piloto(cliente: Client, *, esperada: dict) -> dict:
    detalle = cliente.get(f"/api/v1/plazas/{esperada['id']}")
    if detalle.status_code != 200 or detalle.json() != esperada:
        raise ValueError(
            f"Detalle de la plaza sintética distinto al esperado (HTTP {detalle.status_code})."
        )
    listado = cliente.get("/api/v1/plazas", params={"ugel": esperada["ugel"]})
    if listado.status_code != 200 or esperada not in listado.json()["plazas"]:
        raise ValueError(
            f"La plaza sintética falta en el listado vigente (HTTP {listado.status_code})."
        )
    return {
        "detalle_http": detalle.status_code,
        "listado_http": listado.status_code,
        "plaza": esperada,
    }

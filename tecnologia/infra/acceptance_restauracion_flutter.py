"""Verifica desde Flutter una plaza y una fuente en un entorno de ensayo."""

import argparse
import json
import os
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

from tecnologia.infra.acceptance import run
from tecnologia.infra.acceptance_corpus_flutter import (
    API,
    WEB,
    abrir_fuente_sintetica,
    esperar_texto,
    verificar_fuente,
)
from tecnologia.infra.testing import ROOT
from tecnologia.rag.tests.evaluar_corpus_s5 import PRINCIPAL, cargar_casos

PLAZAS = ROOT / "tecnologia/rag/tests/fixtures/api.json"
CAMPOS_PLAZA = (
    "id",
    "codigo",
    "institucion",
    "ugel",
    "cargo",
    "fecha_publicacion",
    "fecha_cierre",
    "estado",
    "fuente_url",
)


def verificar_plaza(
    page, plaza, salida, *, web_url=WEB, api_url=API, captura="plaza-restaurada.png"
):
    ruta = api_url + "/api/v1/plazas"
    with page.expect_response(lambda r: r.url.split("?", 1)[0] == ruta) as listado:
        page.goto(web_url, wait_until="networkidle")
    assert listado.value.status == 200, f"El listado devolvió HTTP {listado.value.status}."
    plazas = listado.value.json()["plazas"]
    plaza_id = plaza["id"]
    indice = next((i for i, fila in enumerate(plazas) if fila["id"] == plaza_id), None)
    assert indice is not None, f"La plaza {plaza_id} no está en la primera página."

    page.locator("flt-semantics-placeholder").evaluate("element => element.click()")
    with page.expect_response(lambda r: r.url == f"{ruta}/{plaza_id}") as detalle:
        page.get_by_role("button", name="Ver detalle", exact=True).nth(indice).click()
    assert detalle.value.status == 200, f"El detalle devolvió HTTP {detalle.value.status}."
    datos = detalle.value.json()
    for campo in CAMPOS_PLAZA:
        assert datos[campo] == plaza[campo], f"El campo {campo} no coincide para {plaza_id}."

    esperar_texto(page, "Detalle de la plaza")
    for etiqueta in (
        plaza["cargo"],
        plaza["institucion"],
        f"Código: {plaza['codigo']}",
        f"UGEL: {plaza['ugel']}",
        f"Estado: {plaza['estado']}",
        f"Publicación: {plaza['fecha_publicacion']}",
        f"Cierre: {plaza['fecha_cierre']}",
        plaza["fuente_url"],
    ):
        esperar_texto(page, etiqueta)
    enlace = page.get_by_role("button", name="Abrir fuente", exact=True)
    fuente = abrir_fuente_sintetica(page, enlace, plaza["fuente_url"])
    page.screenshot(path=str(salida / captura), full_page=True)
    return {
        **{campo: datos[campo] for campo in CAMPOS_PLAZA},
        "fuente_abierta": fuente,
        "captura": captura,
        "aprobado": True,
    }


def verificar_flutter(
    page,
    salida,
    *,
    plaza,
    caso,
    documentos,
    web_url=WEB,
    api_url=API,
    captura_plaza="plaza-restaurada.png",
):
    """Contrasta una plaza y una fuente en los orígenes del ensayo."""
    datos_plaza = verificar_plaza(
        page, plaza, salida, web_url=web_url, api_url=api_url, captura=captura_plaza
    )
    datos_fuente = verificar_fuente(
        page, caso, documentos, salida, web_url=web_url, api_url=api_url
    )
    return {
        "plaza": datos_plaza,
        "documento": datos_fuente | {"captura": f"{caso['id']}.png"},
    }


def origen_http(valor):
    partes = urlsplit(valor)
    if (
        partes.scheme not in {"http", "https"}
        or not partes.hostname
        or partes.username is not None
        or partes.path not in {"", "/"}
        or partes.query
        or partes.fragment
    ):
        raise argparse.ArgumentTypeError("Indique un origen HTTP(S) sin credenciales ni rutas.")
    return valor.rstrip("/")


def fecha_iso(valor):
    try:
        fecha = date.fromisoformat(valor).isoformat()
    except ValueError as error:
        raise argparse.ArgumentTypeError("Use una fecha AAAA-MM-DD.") from error
    if fecha != valor:
        raise argparse.ArgumentTypeError("Use una fecha AAAA-MM-DD.")
    return fecha


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", type=origen_http, default=API)
    parser.add_argument("--web", type=origen_http, default=WEB)
    parser.add_argument("--plaza", default="demo-001", help="ID de la plaza sintética vigente.")
    parser.add_argument("--caso", default="S5-03", help="Caso de revisión del corpus principal.")
    parser.add_argument(
        "--fechas-piloto",
        nargs=2,
        type=fecha_iso,
        metavar=("PUBLICACION", "CIERRE"),
        help="Fechas esperadas de la plaza sembrada para el piloto (AAAA-MM-DD).",
    )
    parser.add_argument("--output", type=Path, required=True, help="Directorio nuevo de evidencia.")
    args = parser.parse_args(argv)
    plazas = json.loads(PLAZAS.read_text(encoding="utf-8"))["plazas"]
    plaza = next(
        (
            fila
            for fila in plazas
            if fila["id"] == args.plaza and fila["publica"] and fila["estado"] == "VIGENTE"
        ),
        None,
    )
    datos, _, documentos = cargar_casos()
    caso = next(
        (
            fila
            for fila in datos["casos"]
            if fila["id"] == args.caso
            and fila["fase"] == "revision"
            and fila["corpus"] == PRINCIPAL
        ),
        None,
    )
    if plaza is None or caso is None:
        parser.error("Seleccione una plaza sintética vigente y un caso de revisión de S5.")
    captura_plaza = "plaza-restaurada.png"
    if args.fechas_piloto:
        publicacion, cierre = args.fechas_piloto
        if publicacion > cierre:
            parser.error("La fecha de publicación debe ser anterior o igual a la de cierre.")
        plaza = plaza | {"fecha_publicacion": publicacion, "fecha_cierre": cierre}
        captura_plaza = "plaza-piloto.png"
    try:
        args.output.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        parser.error("--output debe apuntar a un directorio nuevo.")

    reporte = {
        "commit": run(["git", "rev-parse", "HEAD"], os.environ).strip(),
        "api_url": args.api,
        "web_url": args.web,
        "apto": False,
    }
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                page = browser.new_page(viewport={"width": 1440, "height": 1200})
                try:
                    reporte.update(
                        verificar_flutter(
                            page,
                            args.output,
                            plaza=plaza,
                            caso=caso,
                            documentos=documentos,
                            web_url=args.web,
                            api_url=args.api,
                            captura_plaza=captura_plaza,
                        )
                    )
                except Exception:
                    page.screenshot(path=str(args.output / "fallo.png"), full_page=True)
                    raise
            finally:
                browser.close()
        reporte["apto"] = True
    finally:
        (args.output / "resultado.json").write_text(
            json.dumps(reporte, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    main()

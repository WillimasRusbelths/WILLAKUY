"""Contrasta la procedencia de los resultados HTTP en la API del piloto interno."""

import argparse
import json
import sys
from pathlib import Path

import httpx
from pydantic import ValidationError
from willakuy_backend.schemas import BusquedaDocumental

from tecnologia.rag.tests.evaluar_corpus_s5 import PRINCIPAL, cargar_casos, contrastar

RUTA_BUSQUEDA = "/api/v1/documentos/buscar"


def verificar_recuperacion(client: httpx.Client, ids_casos=None) -> dict:
    """Consulta el corpus principal con la revisión activa, para los casos acordados."""
    datos, _, documentos = cargar_casos()
    casos = {
        caso["id"]: caso
        for caso in datos["casos"]
        if caso["fase"] == "revision" and caso["corpus"] == PRINCIPAL
    }
    ids = list(casos) if ids_casos is None else list(ids_casos)
    if not ids or len(ids) != len(set(ids)) or any(id_caso not in casos for id_caso in ids):
        raise ValueError("Seleccione casos únicos de revisión del corpus principal.")

    resultados = []
    for id_caso in ids:
        caso = casos[id_caso]
        consulta, limite = caso["consulta"], datos["limite"]
        respuesta = client.get(RUTA_BUSQUEDA, params={"q": consulta, "limite": limite})
        resultado = {"caso": id_caso, "corpus": PRINCIPAL, "http": respuesta.status_code}
        if respuesta.status_code != 200:
            resultados.append({**resultado, "aprobado": False})
            continue
        try:
            cuerpo = BusquedaDocumental.model_validate_json(respuesta.content)
        except ValidationError:
            resultados.append({**resultado, "aprobado": False, "diagnostico": "respuesta_invalida"})
            continue

        fragmentos = [fila.model_dump() for fila in cuerpo.resultados]
        evaluacion = contrastar(caso, documentos, fragmentos)
        consulta_correcta = cuerpo.consulta == consulta
        resultados.append(
            {
                **evaluacion,
                **resultado,
                "consulta_correcta": consulta_correcta,
                "aprobado": evaluacion["aprobado"]
                and consulta_correcta
                and len(fragmentos) <= limite,
            }
        )

    return {"casos": resultados, "apto": all(caso["aprobado"] for caso in resultados)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", required=True, help="Origen HTTP de la API Compose.")
    parser.add_argument("--caso", action="append", help="ID de revisión del corpus principal.")
    parser.add_argument(
        "--salida", required=True, type=Path, help="Ruta nueva para el reporte JSON."
    )
    args = parser.parse_args(argv)
    if args.salida.exists():
        parser.error("La ruta de salida ya existe. Indique un archivo nuevo.")
    try:
        with httpx.Client(base_url=args.api, timeout=15, trust_env=False) as client:
            reporte = verificar_recuperacion(client, args.caso)
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        with args.salida.open("x", encoding="utf-8") as archivo:
            json.dump(reporte, archivo, indent=2, ensure_ascii=False)
            archivo.write("\n")
    except (httpx.HTTPError, OSError, ValueError) as exc:
        print(f"No se completó el contraste de S7 ({type(exc).__name__}).", file=sys.stderr)
        return 2
    return 0 if reporte["apto"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

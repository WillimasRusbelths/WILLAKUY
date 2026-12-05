"""Regresión semántica PN12 contra HTTP público; nunca envía el oráculo al modelo.

Un resultado válido es un filtro mínimo, no sustituye revisión humana del respaldo.
Cualquier mención del día histórico en la consulta vigente requiere revisión manual.
"""

import argparse
import json
import re
import unicodedata
from pathlib import Path

import httpx

CASOS = (
    ("vigente", "¿Cuándo es la adjudicación?", "pn12-fe-erratas", 1),
    ("resolucion", "Busca RESOLUCIÓN DEMO-2027-014.", "pn12-resolucion", 1),
    ("correccion", "¿Qué fecha se corrigió y en qué documento?", "pn12-fe-erratas", 1),
    (
        "historica",
        "¿Qué fecha de adjudicación figuraba originalmente en el cronograma?",
        "pn12-cronograma",
        2,
    ),
    ("abstencion", "¿Cuál es el correo de la mesa virtual?", None, None),
)


def _normalizar(texto):
    return " ".join(
        "".join(
            c
            for c in unicodedata.normalize("NFD", texto.casefold())
            if not unicodedata.combining(c)
        ).split()
    )


def evaluar(caso, respuesta):
    """Exige contenido y cita en la MISMA afirmación; un 503 no es abstención."""
    if caso == "abstencion":
        return (
            respuesta.get("estado") == "sin_evidencia"
            and respuesta.get("afirmaciones") == []
            and respuesta.get("fuentes") == []
        )
    if respuesta.get("estado") != "respondida":
        return False
    documento, pagina = next((d, p) for c, _, d, p in CASOS if c == caso)
    fuentes = {f["cita_id"]: f for f in respuesta.get("fuentes", [])}
    if caso == "correccion":
        respaldadas = [
            a["texto"]
            for a in respuesta.get("afirmaciones", [])
            if any(
                (f := fuentes.get(cita)) is not None
                and f["documento_id"] == documento
                and f["pagina"] == pagina
                for cita in a["citas"]
            )
        ]
        texto = _normalizar(" ".join(respaldadas))
        return bool(
            "cronograma" in texto
            and re.search(r"\b(?:pagina|p\.)\s*2\b", texto)
            and re.search(r"\b15\b", texto)
            and re.search(r"\b18\b", texto)
            and "enero" in texto
            and "2027" in texto
        )
    if caso == "vigente" and any(
        re.search(r"\b15\b", a["texto"]) for a in respuesta.get("afirmaciones", [])
    ):
        return False  # requiere revisión de la distinción histórica, no aprobación automática
    for afirmacion in respuesta.get("afirmaciones", []):
        texto = _normalizar(afirmacion["texto"])
        if caso in {"vigente", "historica"}:
            dia = "18" if caso == "vigente" else "15"
            contenido = bool(re.search(rf"\b{dia} de enero de 2027\b", texto))
        else:
            contenido = bool(re.search(r"\bapr(?:ob|ueb)\w*\b.*\bbases\b", texto))
            contenido = contenido and not re.search(r"\bno\s+(?:se\s+)?apr", texto)
        if contenido and any(
            (f := fuentes.get(cita)) is not None
            and f["documento_id"] == documento
            and f["pagina"] == pagina
            for cita in afirmacion["citas"]
        ):
            return True
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origen", default="https://willakuy-web.onrender.com")
    parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args()
    resultados = []
    with httpx.Client(timeout=35) as cliente:
        for caso, pregunta, _, _ in CASOS:
            item = {"caso": caso, "consulta": pregunta, "aprobacion_automatica": False}
            try:
                r = cliente.post(
                    f"{args.origen.rstrip('/')}/api/v1/documentos/responder",
                    json={"consulta": pregunta},
                )
                item.update(http=r.status_code, respuesta=r.json())
                item["aprobacion_automatica"] = r.status_code == 200 and evaluar(caso, r.json())
            except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
                item["error"] = type(error).__name__  # sin URL con credenciales ni cuerpos privados
            resultados.append(item)
    args.salida.write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
    raise SystemExit(0 if all(r["aprobacion_automatica"] for r in resultados) else 1)


if __name__ == "__main__":
    main()

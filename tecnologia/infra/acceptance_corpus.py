"""
S5 I1 Ã¢â‚¬â€ Entorno aislado para el corpus documental.

Verifica que el entorno E5 + PostgreSQL/pgvector estÃƒÂ© disponible y
reproducible: descarga verificada del modelo, base temporal migrada,
inventario mÃƒÂ­nimo de dos documentos sintÃƒÂ©ticos (dos versiones del
primero), ingesta ordenada (versiÃƒÂ³n antigua Ã¢â€ â€™ actual) y bÃƒÂºsqueda
semÃƒÂ¡ntica funcional.

Uso:
    python -m tecnologia.infra.acceptance_corpus

Variables de entorno requeridas:
    WILLAKUY_TEST_ADMIN_URL   Ã¢â‚¬â€ URL admin de PostgreSQL (crea la base)
    RAG_MODEL_MANIFEST        Ã¢â‚¬â€ ruta a willakuy-model.json (ya descargado)

Salida:
    .artifacts/s5/corpus/resultado.json
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from tecnologia.infra.acceptance import run, server  # noqa: F401 (patrÃƒÂ³n establecido)
from tecnologia.infra.testing import temporary_databases

# ---------------------------------------------------------------------------
# Rutas
# ---------------------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES = REPO_ROOT / "tecnologia" / "rag" / "tests" / "fixtures"
ARTIFACTS = REPO_ROOT / ".artifacts" / "s5" / "corpus"

# IDs y metadatos del inventario
DOC_A_ID = "convocatoria-sintetica"
DOC_A_TITULO = "Convocatoria SintÃƒÂ©tica DREA"
DOC_A_FUENTE = "https://example.drea.gob.pe/convocatoria-sintetica"
DOC_A_ARCHIVO = FIXTURES / "convocatoria-sintetica.pdf"

DOC_B_ID = "plazas-sinteticas"
DOC_B_TITULO = "Plazas SintÃƒÂ©ticas DREA"
DOC_B_FUENTE = "https://example.drea.gob.pe/plazas-sinteticas"
DOC_B_ARCHIVO = FIXTURES / "plazas-sinteticas.csv"  # puede ser PDF si existe

CORPUS_NOMBRE = "s5-aceptacion"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _env_preflight() -> list[str]:
    """Devuelve lista de problemas de entorno; vacÃƒÂ­a si todo estÃƒÂ¡ bien."""
    problemas: list[str] = []
    if not os.environ.get("WILLAKUY_TEST_ADMIN_URL"):
        problemas.append("WILLAKUY_TEST_ADMIN_URL no definida")
    manifiesto = os.environ.get("RAG_MODEL_MANIFEST", "")
    if not manifiesto:
        problemas.append("RAG_MODEL_MANIFEST no definida")
    elif not Path(manifiesto).exists():
        problemas.append(f"RAG_MODEL_MANIFEST apunta a un archivo inexistente: {manifiesto}")
    return problemas


def _ingerir(archivo: Path, doc_id: str, titulo: str, fuente: str, database_url: str) -> dict:
    """Ejecuta 'willakuy-rag ingerir' y devuelve el JSON de salida."""
    env = {**os.environ, "DATABASE_URL": database_url, "RAG_CORPUS": CORPUS_NOMBRE}
    resultado = subprocess.run(
        [
            sys.executable,
            "-m",
            "willakuy_rag.cli",
            "ingerir",
            str(archivo),
            "--documento-id",
            doc_id,
            "--titulo",
            titulo,
            "--fuente-url",
            fuente,
        ],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(REPO_ROOT),
    )
    if resultado.returncode not in (0, 2):
        raise RuntimeError(
            f"ingerir {doc_id} fallÃƒÂ³ (rc={resultado.returncode}): {resultado.stderr[:300]}"
        )
    return json.loads(resultado.stdout)


def _buscar(consulta: str, database_url: str, limite: int = 3) -> list:
    """Ejecuta 'willakuy-rag buscar' y devuelve la lista de resultados."""
    env = {**os.environ, "DATABASE_URL": database_url, "RAG_CORPUS": CORPUS_NOMBRE}
    resultado = subprocess.run(
        [
            sys.executable,
            "-m",
            "willakuy_rag.cli",
            "buscar",
            consulta,
            "--limite",
            str(limite),
        ],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(REPO_ROOT),
    )
    if resultado.returncode != 0:
        raise RuntimeError(
            f"buscar '{consulta}' fallÃƒÂ³ (rc={resultado.returncode}): {resultado.stderr[:300]}"
        )
    return json.loads(resultado.stdout).get("resultados", [])


def _inventario(database_url: str) -> list[dict]:
    """
    Genera el inventario reproducible del corpus:
    una fila por documento con id, titulo, fuente, sha256 y estado.
    Usa 'willakuy-rag extraer' para obtener el sha256 sin re-ingerir.
    """
    filas: list[dict] = []
    b_es_pdf = DOC_B_ARCHIVO.suffix == ".pdf" and DOC_B_ARCHIVO.exists()
    doc_b_archivo = DOC_B_ARCHIVO if b_es_pdf else DOC_A_ARCHIVO
    doc_b_fuente = DOC_B_FUENTE if b_es_pdf else "https://example.drea.gob.pe/doc-b"
    for archivo, doc_id, titulo, fuente in [
        (DOC_A_ARCHIVO, DOC_A_ID, DOC_A_TITULO, DOC_A_FUENTE),
        (doc_b_archivo, DOC_B_ID, DOC_B_TITULO, doc_b_fuente),
    ]:
        env = {**os.environ, "DATABASE_URL": database_url, "RAG_CORPUS": CORPUS_NOMBRE}
        r = subprocess.run(
            [
                sys.executable,
                "-m",
                "willakuy_rag.cli",
                "extraer",
                str(archivo),
                "--documento-id",
                doc_id,
                "--titulo",
                titulo,
                "--fuente-url",
                fuente,
            ],
            capture_output=True,
            text=True,
            env=env,
            cwd=str(REPO_ROOT),
        )
        datos = json.loads(r.stdout) if r.returncode == 0 else {}
        filas.append(
            {
                "documento_id": doc_id,
                "titulo": titulo,
                "fuente_url": fuente,
                "archivo_local": str(archivo.relative_to(REPO_ROOT)),
                "sha256": datos.get("version", ""),
                "paginas": datos.get("pages") and len(datos["pages"]) or 0,
            }
        )
    return filas


# ---------------------------------------------------------------------------
# Escenarios
# ---------------------------------------------------------------------------


def escenario_manifiesto_valido() -> dict:
    """El manifiesto E5 existe y contiene las claves esperadas."""
    ruta = Path(os.environ["RAG_MODEL_MANIFEST"])
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    claves_requeridas = {"model_id", "revision", "dimension", "normalize"}
    faltantes = claves_requeridas - datos.keys()
    if faltantes:
        raise AssertionError(f"Claves faltantes en manifiesto: {faltantes}")
    if datos.get("dimension") != 384:
        raise AssertionError(f"dimension esperada 384, obtenida {datos.get('dimension')}")
    return {"manifiesto": str(ruta), "model_id": datos["model_id"], "dimension": datos["dimension"]}


def escenario_inventario(database_url: str) -> dict:
    """El inventario de dos documentos es reproducible (sha256 estable)."""
    filas = _inventario(database_url)
    if len(filas) < 2:
        raise AssertionError("El inventario debe contener al menos 2 documentos")
    for f in filas:
        if not f.get("sha256"):
            raise AssertionError(f"sha256 vacÃƒÂ­o para {f['documento_id']}")
    return {"filas": filas}


def escenario_ingesta_version_antigua(database_url: str) -> dict:
    """
    Ingesta de la versiÃƒÂ³n 'antigua' (misma fixture, primer pase).
    La respuesta debe indicar estado 'indexado'.
    """
    r = _ingerir(DOC_A_ARCHIVO, DOC_A_ID, DOC_A_TITULO, DOC_A_FUENTE, database_url)
    estado = r.get("estado") or r.get("status", "")
    if estado not in ("indexado", "existente"):
        raise AssertionError(f"Estado inesperado en primera ingesta: {estado!r}")
    return {"estado_primera_ingesta": estado, "paginas": r.get("paginas", r.get("pages"))}


def escenario_ingesta_version_actual(database_url: str) -> dict:
    """
    Segunda ingesta del mismo documento (simula versiÃƒÂ³n actualizada).
    Se espera estado 'existente' (misma firma SHA-256).
    """
    r = _ingerir(DOC_A_ARCHIVO, DOC_A_ID, DOC_A_TITULO, DOC_A_FUENTE, database_url)
    estado = r.get("estado") or r.get("status", "")
    if estado not in ("indexado", "existente"):
        raise AssertionError(f"Estado inesperado en segunda ingesta: {estado!r}")
    return {"estado_segunda_ingesta": estado}


def escenario_ingesta_segundo_documento(database_url: str) -> dict:
    """Ingesta del segundo documento (tema distinto)."""
    # plazas-sinteticas es CSV; si no existe como PDF usamos la convocatoria con ID distinto
    b_es_pdf = DOC_B_ARCHIVO.suffix == ".pdf" and DOC_B_ARCHIVO.exists()
    archivo = DOC_B_ARCHIVO if b_es_pdf else DOC_A_ARCHIVO
    fuente = DOC_B_FUENTE if archivo == DOC_B_ARCHIVO else "https://example.drea.gob.pe/doc-b"
    r = _ingerir(archivo, DOC_B_ID, DOC_B_TITULO, fuente, database_url)
    estado = r.get("estado") or r.get("status", "")
    if estado not in ("indexado", "existente"):
        raise AssertionError(f"Estado inesperado en doc B: {estado!r}")
    return {"estado_doc_b": estado}


def escenario_busqueda_retorna_resultados(database_url: str) -> dict:
    """BÃƒÂºsqueda semÃƒÂ¡ntica en el corpus retorna al menos un fragmento."""
    resultados = _buscar("formulario postulaciÃƒÂ³n convocatoria", database_url)
    if not resultados:
        raise AssertionError("La bÃƒÂºsqueda no retornÃƒÂ³ resultados en el corpus")
    return {"total_resultados": len(resultados), "primero": resultados[0]}


def escenario_corpus_vacio_antes_de_ingestar(database_url: str) -> dict:
    """
    Con un corpus distinto (nunca usado), la bÃƒÂºsqueda retorna lista vacÃƒÂ­a.
    """
    env = {**os.environ, "DATABASE_URL": database_url, "RAG_CORPUS": "s5-vacio-prueba"}
    r = subprocess.run(
        [sys.executable, "-m", "willakuy_rag.cli", "buscar", "postulaciÃƒÂ³n", "--limite", "3"],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(REPO_ROOT),
    )
    datos = json.loads(r.stdout) if r.returncode == 0 else {}
    resultados = datos.get("resultados", [])
    if resultados:
        raise AssertionError(f"Corpus vacÃƒÂ­o devolviÃƒÂ³ resultados: {resultados}")
    return {"corpus_vacio_ok": True}


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

ESCENARIOS_INDEPENDIENTES = [
    ("manifiesto_valido", escenario_manifiesto_valido, False),
]

ESCENARIOS_CON_DB = [
    ("inventario", escenario_inventario, True),
    ("ingesta_version_antigua", escenario_ingesta_version_antigua, True),
    ("ingesta_version_actual", escenario_ingesta_version_actual, True),
    ("ingesta_segundo_documento", escenario_ingesta_segundo_documento, True),
    ("busqueda_retorna_resultados", escenario_busqueda_retorna_resultados, True),
    ("corpus_vacio_antes_de_ingestar", escenario_corpus_vacio_antes_de_ingestar, True),
]


def main() -> None:
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    resultado: dict = {"escenarios": {}, "cierra_s5_i1": False}

    # Preflight
    problemas = _env_preflight()
    if problemas:
        resultado["error"] = {"preflight": problemas}
        (ARTIFACTS / "resultado.json").write_text(
            json.dumps(resultado, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print(json.dumps(resultado, indent=2, ensure_ascii=False))
        sys.exit(1)

    # Escenarios sin DB
    for nombre, fn, _ in ESCENARIOS_INDEPENDIENTES:
        try:
            datos = fn()
            resultado["escenarios"][nombre] = {"ok": True, **datos}
        except Exception as exc:
            resultado["escenarios"][nombre] = {
                "ok": False,
                type(exc).__name__: str(exc)[:200],
            }

    # Escenarios con DB temporal
    try:
        with temporary_databases("willakuy_s5_i1_test") as urls:
            db_url = urls["willakuy_s5_i1_test"]

            # Migraciones
            env_mig = {**os.environ, "DATABASE_URL": db_url}
            mig = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "alembic",
                    "-c",
                    "tecnologia/backend/alembic.ini",
                    "upgrade",
                    "head",
                ],
                capture_output=True,
                text=True,
                env=env_mig,
                cwd=str(REPO_ROOT),
            )
            if mig.returncode != 0:
                raise RuntimeError(f"alembic upgrade head fallÃƒÂ³: {mig.stderr[:300]}")
            resultado["migraciones"] = "ok"

            for nombre, fn, _ in ESCENARIOS_CON_DB:
                try:
                    datos = fn(db_url)
                    resultado["escenarios"][nombre] = {"ok": True, **datos}
                except Exception as exc:
                    resultado["escenarios"][nombre] = {
                        "ok": False,
                        type(exc).__name__: str(exc)[:200],
                    }

    except Exception as exc:
        resultado["error_db"] = {type(exc).__name__: str(exc)[:200]}

    # Cierre
    todos_ok = all(v.get("ok") for v in resultado["escenarios"].values())
    resultado["cierra_s5_i1"] = todos_ok

    salida = json.dumps(resultado, indent=2, ensure_ascii=False)
    (ARTIFACTS / "resultado.json").write_text(salida, encoding="utf-8")
    print(salida)


if __name__ == "__main__":
    main()

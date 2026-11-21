"""Ensaya el piloto interno de S7 con el perfil Compose y servicios reales."""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from secrets import token_hex
from tempfile import TemporaryDirectory

import httpx
from sqlalchemy import URL, create_engine, text

from tecnologia.backend.tests.verificacion_api_piloto import (
    verificar_plaza_piloto,
    verificar_salud_y_cors,
)
from tecnologia.infra import acceptance_restauracion_flutter as flutter
from tecnologia.infra.acceptance import run
from tecnologia.infra.testing import ROOT
from tecnologia.rag.tests.evaluar_corpus_s5 import AUXILIAR, PRINCIPAL, cargar_casos, ingerir
from tecnologia.rag.tests.evaluation.piloto import RUTA_BUSQUEDA, verificar_recuperacion

DISPONIBILIDAD = "/api/v1/documentos/disponibilidad"
CASOS = ("S5-03", "S5-04")
PERFIL_E5 = ROOT / "tecnologia/rag/tests/evaluation/perfil_e5.py"
ORIGEN_AJENO = "http://localhost:18081"


def compose(entorno, proyecto, *args, entrada=None, esperado=0):
    comando = [
        "docker",
        "compose",
        "-p",
        proyecto,
        "--env-file",
        "tecnologia/infra/.env.s7.example",
        "-f",
        "tecnologia/infra/compose.yaml",
        *args,
    ]
    proceso = subprocess.run(
        comando, cwd=ROOT, env=entorno, input=entrada, capture_output=True, encoding="utf-8"
    )
    if proceso.returncode != esperado:
        # El entorno contiene una contraseña efímera. No imprimir stderr ni la configuración.
        raise RuntimeError(f"Compose {args[0]} terminó con código {proceso.returncode}.")
    return proceso.stdout.strip()


def preparar_datos(entorno, configuracion, manifiesto):
    db = configuracion["services"]["db"]
    credenciales = db["environment"]
    url = URL.create(
        "postgresql+psycopg",
        username=credenciales["POSTGRES_USER"],
        password=credenciales["POSTGRES_PASSWORD"],
        host="127.0.0.1",
        port=int(db["ports"][0]["published"]),
        database=credenciales["POSTGRES_DB"],
    )
    engine = create_engine(url)
    try:
        with engine.connect() as conexion:
            versiones_sql = {
                "postgresql": conexion.scalar(text("SHOW server_version")),
                "pgvector": conexion.scalar(
                    text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
                ),
                "alembic": conexion.scalar(text("SELECT version_num FROM alembic_version")),
            }
    finally:
        engine.dispose()
    if versiones_sql["alembic"] != "0002_corpus_rag" or not versiones_sql["pgvector"]:
        raise RuntimeError("La base aislada no tiene la revisión o extensión esperada por EL1.")

    entorno_datos = entorno | {
        "DATABASE_URL": url.render_as_string(hide_password=False),
        "RAG_MODEL_MANIFEST": str(manifiesto),
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
    }
    siembra = json.loads(
        run([sys.executable, "-m", "tecnologia.infra.plazas_piloto"], entorno_datos)
    )
    importacion = siembra["importacion"]
    if importacion["aceptadas"] != 4 or importacion["rechazadas"] != 1:
        raise RuntimeError("La importación de plazas no coincide con EL1.")

    _, inventarios, _ = cargar_casos()
    ingestas = {}
    for lote, corpus, cantidad in (
        ("auxiliar", AUXILIAR, 1),
        ("base", PRINCIPAL, 2),
        ("revision", PRINCIPAL, 1),
    ):
        resultado = ingerir(inventarios[lote], corpus, entorno_datos)
        ingestas[lote] = resultado
        if len(resultado["procesados"]) != cantidad or resultado["pendientes"]:
            raise RuntimeError(f"La ingesta {lote} no coincide con EL1.")
    return versiones_sql, siembra, ingestas


def comprobar_fase(cliente, web, plaza, *, disponible):
    if disponible:
        limite = time.monotonic() + 120
        while cliente.get(DISPONIBILIDAD).status_code != 200:
            if time.monotonic() >= limite:
                raise RuntimeError("E5 no alcanzó la disponibilidad documental.")
            time.sleep(1)
    salud = verificar_salud_y_cors(
        cliente, origen_web=web, origen_ajeno=ORIGEN_AJENO, documento_disponible=disponible
    )
    plaza_http = verificar_plaza_piloto(cliente, esperada=plaza)

    if disponible:
        busqueda = verificar_recuperacion(cliente, CASOS)
        if not busqueda["apto"]:
            raise RuntimeError("La procedencia documental no coincide con EL1.")
    else:
        datos, _, _ = cargar_casos()
        consulta = next(caso["consulta"] for caso in datos["casos"] if caso["id"] == CASOS[0])
        respuesta = cliente.get(RUTA_BUSQUEDA, params={"q": consulta, "limite": datos["limite"]})
        busqueda = {"http": respuesta.status_code, "codigo": respuesta.json().get("codigo")}
        if busqueda != {"http": 503, "codigo": "SERVICIO_NO_DISPONIBLE"}:
            raise RuntimeError("La búsqueda no informó la indisponibilidad de E5.")
    return {"salud_y_cors": salud, "plaza": plaza_http, "busqueda": busqueda}


def ensayar(entorno, proyecto, manifiesto, salida, reporte, invalido):
    configuracion = json.loads(compose(entorno, proyecto, "config", "--format", "json"))
    servicios = configuracion["services"]
    api = f"http://127.0.0.1:{servicios['api']['ports'][0]['published']}"
    web = f"http://127.0.0.1:{servicios['web']['ports'][0]['published']}"
    if servicios["api"]["environment"]["WILLAKUY_CORS_ORIGINS"] != web:
        raise ValueError("Configure un CLIENT_ORIGIN que coincida con el puerto web del piloto.")
    reporte["origenes"] = {"api": api, "web": web, "ajeno": ORIGEN_AJENO}
    reporte["versiones"] = {
        "docker": run(["docker", "version", "--format", "{{.Server.Version}}"], entorno).strip(),
        "compose": run(["docker", "compose", "version", "--short"], entorno).strip(),
        "flutter": json.loads(run(["flutter", "--version", "--machine"], entorno))[
            "frameworkVersion"
        ],
    }

    compose(entorno, proyecto, "build", "migrate")
    compose(entorno, proyecto, "up", "-d", "--wait", "db")
    compose(entorno, proyecto, "run", "--rm", "migrate")
    sql, siembra, ingestas = preparar_datos(entorno, configuracion, manifiesto)
    reporte["versiones"].update(sql)
    reporte["siembra"] = siembra
    reporte["ingestas"] = ingestas
    plaza = siembra["plaza_esperada"]

    subprocess.run(
        ["flutter", "pub", "get", "--enforce-lockfile"],
        cwd=ROOT / "tecnologia/app",
        env=entorno,
        check=True,
    )
    subprocess.run(
        [
            "flutter",
            "build",
            "web",
            "--no-pub",
            "--release",
            "--no-web-resources-cdn",
            f"--dart-define=API_BASE_URL={api}",
        ],
        cwd=ROOT / "tecnologia/app",
        env=entorno,
        check=True,
    )
    compose(entorno, proyecto, "up", "-d", "--wait", "--wait-timeout", "180", "web")
    with httpx.Client(base_url=api, timeout=15, trust_env=False) as cliente:
        reporte["web_http"] = cliente.get(web).status_code
        if reporte["web_http"] != 200:
            raise RuntimeError("Flutter Web no respondió HTTP 200.")

        perfil = PERFIL_E5.read_text(encoding="utf-8")
        comprobar_perfil = ("exec", "-T", "api", "/app/.venv/bin/python", "-")
        reporte["perfil_valido"] = json.loads(
            compose(entorno, proyecto, *comprobar_perfil, entrada=perfil)
        )
        reporte["inicial"] = comprobar_fase(cliente, web, plaza, disponible=True)
        flutter.main(
            [
                "--api",
                api,
                "--web",
                web,
                "--plaza",
                plaza["id"],
                "--caso",
                CASOS[0],
                "--fechas-piloto",
                plaza["fecha_publicacion"],
                plaza["fecha_cierre"],
                "--output",
                str(salida / "flutter"),
            ]
        )
        reporte["flutter"] = json.loads(
            (salida / "flutter/resultado.json").read_text(encoding="utf-8")
        )

        entorno_invalido = entorno | {"RAG_MODEL_DIR": str(invalido)}
        reiniciar = ("up", "-d", "--no-deps", "--force-recreate", "--wait", "api")
        compose(entorno_invalido, proyecto, *reiniciar)
        reporte["perfil_invalido"] = json.loads(
            compose(entorno_invalido, proyecto, *comprobar_perfil, entrada=perfil, esperado=1)
        )
        if reporte["perfil_invalido"].get("diagnostico") != "manifiesto_invalido":
            raise RuntimeError("El perfil E5 no diagnosticó el manifiesto inválido.")
        reporte["fallo_e5"] = comprobar_fase(cliente, web, plaza, disponible=False)

        compose(entorno, proyecto, *reiniciar)
        reporte["recuperacion"] = comprobar_fase(cliente, web, plaza, disponible=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modelo", type=Path, required=True, help="Directorio E5 verificado.")
    parser.add_argument("--output", type=Path, required=True, help="Directorio nuevo de evidencia.")
    args = parser.parse_args(argv)
    salida = args.output.resolve()
    manifiesto = args.modelo.resolve() / "willakuy-model.json"
    if not manifiesto.is_file():
        parser.error("El directorio E5 debe contener willakuy-model.json.")
    salida.mkdir(parents=True, exist_ok=False)
    proyecto = f"willakuy-s7-piloto-{token_hex(4)}"
    entorno = os.environ | {
        "RAG_MODEL_DIR": str(manifiesto.parent),
        "RAG_CORPUS": PRINCIPAL,
        "POSTGRES_PASSWORD": token_hex(24),
    }
    reporte = {
        "commit": run(["git", "rev-parse", "HEAD"], entorno).strip(),
        "proyecto": proyecto,
        "apto": False,
    }
    try:
        with TemporaryDirectory(prefix="willakuy-e5-invalido-") as temporal:
            invalido = Path(temporal)
            # El usuario sin privilegios del contenedor debe poder leer el manifiesto de prueba.
            invalido.chmod(0o755)
            manifiesto_invalido = invalido / manifiesto.name
            manifiesto_invalido.write_text("{}\n", encoding="utf-8")
            manifiesto_invalido.chmod(0o644)
            # Registrar solo estado y nombres del proyecto aislado, sin exportar su entorno.
            try:
                ensayar(entorno, proyecto, manifiesto, salida, reporte, invalido)
            finally:
                compose(entorno, proyecto, "down")
            contenedores = compose(entorno, proyecto, "ps", "--all", "--quiet").splitlines()
            volumen = proyecto + "_postgres_data"
            volumen_preservado = run(
                ["docker", "volume", "inspect", "--format", "{{.Name}}", volumen], entorno
            ).strip()
            reporte["parada"] = {
                "contenedores": len(contenedores),
                "volumen_conservado": volumen_preservado,
            }
            if contenedores or volumen_preservado != volumen:
                raise RuntimeError("La parada no conservó solo el volumen del piloto.")
        reporte["apto"] = True
    finally:
        (salida / "resultado.json").write_text(
            json.dumps(reporte, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    main()

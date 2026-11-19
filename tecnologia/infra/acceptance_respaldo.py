"""Aceptación de respaldo y restauración aislados con PostgreSQL real (S6, I1)."""

import json
import os
import subprocess
import sys
import time

import psycopg

from tecnologia.infra import respaldo
from tecnologia.infra.respaldo import RespaldoError
from tecnologia.infra.testing import ROOT, temporary_databases

ARTIFACTS = ROOT / ".artifacts" / "s6" / "respaldo"
ARCHIVO = ARTIFACTS / "origen.dump"


def _conectar(url):
    return psycopg.connect(respaldo._dsn(url), autocommit=True)


def _migrar(url):
    proceso = subprocess.run(
        [
            sys.executable,
            "-m",
            "alembic",
            "-c",
            "tecnologia/backend/alembic.ini",
            "upgrade",
            "head",
        ],
        cwd=ROOT,
        env={**os.environ, "DATABASE_URL": url},
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proceso.returncode != 0:
        raise RuntimeError("alembic upgrade head falló: " + proceso.stderr[:300])


def _preparar_origen(url):
    _migrar(url)
    with _conectar(url) as conexion:
        conexion.execute("CREATE EXTENSION IF NOT EXISTS vector")
        conexion.execute(
            "CREATE TABLE s6_verificacion "
            "(id integer PRIMARY KEY, texto text NOT NULL, embedding vector(3))"
        )
        conexion.execute(
            "INSERT INTO s6_verificacion VALUES "
            "(1, 'Docente de aula', '[1,0,0]'), (2, 'Auxiliar de educación', '[0,1,0]')"
        )


def _rechazo(funcion, mensaje_esperado=None):
    try:
        funcion()
    except RespaldoError as error:
        texto = str(error)
        if mensaje_esperado:
            assert mensaje_esperado in texto, texto
        return texto[:160]
    raise AssertionError("La operación debía rechazarse y se aceptó.")


def escenario_respaldo_con_hash(urls, ctx):
    inicio = time.perf_counter()
    resultado = respaldo.respaldar(urls["origen"], ARCHIVO)
    segundos = round(time.perf_counter() - inicio, 2)
    assert len(resultado["sha256"]) == 64 and resultado["bytes"] > 0
    assert resultado["sha256"] == respaldo.sha256_de(ARCHIVO)
    assert resultado["pgvector"] and resultado["alembic"]
    ctx["respaldo"] = resultado
    campos = ("sha256", "bytes", "postgresql", "pgvector", "alembic")
    return {**{campo: resultado[campo] for campo in campos}, "segundos": segundos}


def escenario_restauracion_en_destino_nuevo(urls, ctx):
    anterior = ctx["respaldo"]
    inicio = time.perf_counter()
    resultado = respaldo.restaurar(
        ARCHIVO, urls["destino"], origen=urls["origen"], sha256=anterior["sha256"]
    )
    segundos = round(time.perf_counter() - inicio, 2)
    inventario = respaldo.inventario_tablas(urls["destino"])
    assert inventario == ctx["inventario_origen"], inventario
    assert inventario["public.s6_verificacion"] == 2
    assert resultado["pgvector"] == anterior["pgvector"]
    assert resultado["alembic"] == anterior["alembic"]
    return {
        "tablas": len(inventario),
        "filas_s6_verificacion": inventario["public.s6_verificacion"],
        "pgvector": resultado["pgvector"],
        "alembic": resultado["alembic"],
        "segundos": segundos,
    }


def escenario_rechaza_archivo_invalido(urls, ctx):
    basura = ARTIFACTS / "basura.dump"
    basura.write_bytes(b"esto no es un respaldo")
    datos = ARCHIVO.read_bytes()
    truncado = ARTIFACTS / "truncado.dump"
    truncado.write_bytes(datos[: len(datos) // 2])
    rechazos = {}
    for nombre, ruta in (("basura", basura), ("truncado", truncado)):
        rechazos[nombre] = _rechazo(
            lambda ruta=ruta: respaldo.restaurar(ruta, urls["invalido"], origen=urls["origen"])
        )
    assert respaldo.destino_vacio(urls["invalido"])
    return {"rechazos": rechazos, "destino_intacto": True}


def escenario_rechaza_destino_ocupado(urls, ctx):
    with _conectar(urls["ocupado"]) as conexion:
        conexion.execute("CREATE TABLE previo (id integer PRIMARY KEY)")
        conexion.execute("INSERT INTO previo VALUES (1)")
    antes = respaldo.inventario_tablas(urls["ocupado"])
    mensaje = _rechazo(
        lambda: respaldo.restaurar(ARCHIVO, urls["ocupado"], origen=urls["origen"]),
        "no está vacío",
    )
    assert respaldo.inventario_tablas(urls["ocupado"]) == antes == {"public.previo": 1}
    return {"error": mensaje, "estado_conservado": True}


def escenario_rechaza_destino_igual_al_origen(urls, ctx):
    mensaje = _rechazo(
        lambda: respaldo.restaurar(ARCHIVO, urls["origen"], origen=urls["origen"]),
        "origen",
    )
    assert respaldo.inventario_tablas(urls["origen"]) == ctx["inventario_origen"]
    return {"error": mensaje, "origen_intacto": True}


def escenario_reversion_transaccional(urls, ctx):
    # Un tipo con el nombre de una tabla del respaldo hace fallar pg_restore a mitad de camino.
    with _conectar(urls["conflicto"]) as conexion:
        conexion.execute("CREATE TYPE public.s6_verificacion AS ENUM ('previo')")
    assert respaldo.destino_vacio(urls["conflicto"])
    mensaje = _rechazo(
        lambda: respaldo.restaurar(ARCHIVO, urls["conflicto"], origen=urls["origen"]),
        "se revirtió",
    )
    # Sin tablas ni extensión: nada de lo creado antes del error sobrevivió.
    assert respaldo.destino_vacio(urls["conflicto"])
    assert respaldo.inventario_tablas(urls["conflicto"]) == {}
    return {"error": mensaje, "destino_igual_que_antes": True}


ESCENARIOS = [
    ("respaldo_con_hash", escenario_respaldo_con_hash),
    ("restauracion_en_destino_nuevo", escenario_restauracion_en_destino_nuevo),
    ("rechaza_archivo_invalido", escenario_rechaza_archivo_invalido),
    ("rechaza_destino_ocupado", escenario_rechaza_destino_ocupado),
    ("rechaza_destino_igual_al_origen", escenario_rechaza_destino_igual_al_origen),
    ("reversion_transaccional", escenario_reversion_transaccional),
]


def main():
    if not os.environ.get("WILLAKUY_TEST_ADMIN_URL"):
        print(json.dumps({"ok": False, "error": "Configure WILLAKUY_TEST_ADMIN_URL."}))
        return 1
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=False
    ).stdout.strip()
    escenarios = {}
    contexto = {}
    with temporary_databases("origen", "destino", "invalido", "ocupado", "conflicto") as urls:
        _preparar_origen(urls["origen"])
        contexto["inventario_origen"] = respaldo.inventario_tablas(urls["origen"])
        for nombre, funcion in ESCENARIOS:
            try:
                escenarios[nombre] = {"ok": True, **funcion(urls, contexto)}
            except Exception as error:
                escenarios[nombre] = {"ok": False, error.__class__.__name__: str(error)[:300]}
    resultado = {
        "commit": commit,
        "escenarios": escenarios,
        "cierra_s6_i1": all(e["ok"] for e in escenarios.values()),
    }
    (ARTIFACTS / "resultado.json").write_text(
        json.dumps(resultado, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(resultado, indent=2))
    return 0 if resultado["cierra_s6_i1"] else 1


if __name__ == "__main__":
    sys.exit(main())

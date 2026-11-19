"""Respaldo y restauración aislados de PostgreSQL para comprobaciones (S6, I1).

Usa pg_dump y pg_restore 16 del contenedor de pruebas; no se importa desde la aplicación.
No se pasan contraseñas a los procesos: se conectan por el socket local del contenedor.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url

CABECERA = b"PGDMP"
SISTEMA = ("pg_catalog", "information_schema", "pg_toast")


class RespaldoError(RuntimeError):
    """El respaldo o la restauración se rechazaron sin alterar las bases."""


def _contenedor():
    return os.environ.get("WILLAKUY_PG_CONTAINER", "willakuy-pg16")


def _dsn(url):
    return make_url(url).set(drivername="postgresql").render_as_string(hide_password=False)


def _usuario_y_base(url):
    parsed = make_url(url)
    if not parsed.database:
        raise RespaldoError("La URL no indica una base de datos.")
    return parsed.username or "postgres", parsed.database


def _misma_base(a, b):
    ua, ub = make_url(a), make_url(b)
    return (ua.host, ua.port, ua.database) == (ub.host, ub.port, ub.database)


def _docker(args, entrada=None):
    comando = ["docker", "exec"]
    if entrada is not None:
        comando.append("-i")
    comando += [_contenedor(), *args]
    return subprocess.run(comando, input=entrada, capture_output=True, check=False)


def _texto(proceso):
    return proceso.stderr.decode("utf-8", "replace").strip()[:300]


def sha256_de(archivo):
    resumen = hashlib.sha256()
    with Path(archivo).open("rb") as flujo:
        for bloque in iter(lambda: flujo.read(1024 * 1024), b""):
            resumen.update(bloque)
    return resumen.hexdigest()


def metadatos(url):
    """Versión de PostgreSQL, de pgvector y revisión de Alembic de una base."""
    with psycopg.connect(_dsn(url), connect_timeout=5) as conexion:
        pg = conexion.execute("SHOW server_version").fetchone()[0]
        vector = conexion.execute(
            "SELECT extversion FROM pg_extension WHERE extname = 'vector'"
        ).fetchone()
        alembic = None
        if conexion.execute("SELECT to_regclass('public.alembic_version')").fetchone()[0]:
            fila = conexion.execute("SELECT version_num FROM public.alembic_version").fetchone()
            alembic = fila[0] if fila else None
    return {"postgresql": pg, "pgvector": vector[0] if vector else None, "alembic": alembic}


def inventario_tablas(url):
    """Filas por tabla de usuario; sirve para comparar origen y destino."""
    with psycopg.connect(_dsn(url), connect_timeout=5) as conexion:
        tablas = conexion.execute(
            "SELECT schemaname, tablename FROM pg_tables WHERE schemaname <> ALL(%s) ORDER BY 1, 2",
            (list(SISTEMA),),
        ).fetchall()
        resultado = {}
        for esquema, tabla in tablas:
            consulta = sql.SQL("SELECT count(*) FROM {}.{}").format(
                sql.Identifier(esquema), sql.Identifier(tabla)
            )
            resultado[f"{esquema}.{tabla}"] = conexion.execute(consulta).fetchone()[0]
    return resultado


def destino_vacio(url):
    """Sin objetos de usuario ni extensiones distintas de plpgsql."""
    with psycopg.connect(_dsn(url), connect_timeout=5) as conexion:
        objetos = conexion.execute(
            "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
            "WHERE n.nspname <> ALL(%s) AND n.nspname !~ '^pg_' "
            "AND c.relkind IN ('r', 'p', 'v', 'm', 'S', 'f')",
            (list(SISTEMA),),
        ).fetchone()[0]
        extensiones = conexion.execute(
            "SELECT count(*) FROM pg_extension WHERE extname <> 'plpgsql'"
        ).fetchone()[0]
    return objetos == 0 and extensiones == 0


def validar_archivo(archivo):
    ruta = Path(archivo)
    if not ruta.is_file() or ruta.stat().st_size == 0:
        raise RespaldoError("El archivo de respaldo no existe o está vacío.")
    with ruta.open("rb") as flujo:
        if flujo.read(len(CABECERA)) != CABECERA:
            raise RespaldoError("El archivo no es un respaldo pg_dump en formato personalizado.")
    listado = _docker(["pg_restore", "--list"], ruta.read_bytes())
    if listado.returncode != 0:
        raise RespaldoError("pg_restore no pudo leer el respaldo: " + _texto(listado))
    return ruta


def respaldar(origen, archivo):
    usuario, base = _usuario_y_base(origen)
    try:
        meta = metadatos(origen)
    except psycopg.Error as error:
        raise RespaldoError("No se pudo leer la base de origen.") from error
    volcado = _docker(["pg_dump", "-Fc", "-U", usuario, "-d", base])
    if volcado.returncode != 0 or not volcado.stdout.startswith(CABECERA):
        raise RespaldoError("pg_dump falló: " + _texto(volcado))
    ruta = Path(archivo)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    parcial = ruta.with_suffix(ruta.suffix + ".parcial")
    parcial.write_bytes(volcado.stdout)
    parcial.replace(ruta)
    return {
        "archivo": str(ruta),
        "sha256": sha256_de(ruta),
        "bytes": ruta.stat().st_size,
        "origen": base,
        **meta,
    }


def restaurar(archivo, destino, origen=None, sha256=None):
    """Restaura en una base vacía y distinta, en una sola transacción."""
    ruta = validar_archivo(archivo)
    huella = sha256_de(ruta)
    if sha256 and sha256.lower() != huella:
        raise RespaldoError("El SHA-256 del archivo no coincide con el esperado.")
    if origen and _misma_base(origen, destino):
        raise RespaldoError("El destino no puede ser la base de origen.")
    usuario, base = _usuario_y_base(destino)
    try:
        vacio = destino_vacio(destino)
    except psycopg.Error as error:
        raise RespaldoError("No se pudo comprobar el destino.") from error
    if not vacio:
        raise RespaldoError("El destino no está vacío; se conserva sin cambios.")
    resultado = _docker(
        [
            "pg_restore",
            "--single-transaction",
            "--exit-on-error",
            "--no-owner",
            "-U",
            usuario,
            "-d",
            base,
        ],
        ruta.read_bytes(),
    )
    if resultado.returncode != 0:
        raise RespaldoError("pg_restore falló y la transacción se revirtió: " + _texto(resultado))
    return {"archivo": str(ruta), "sha256": huella, "destino": base, **metadatos(destino)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    orden = parser.add_subparsers(dest="orden", required=True)
    resp = orden.add_parser("respaldar")
    resp.add_argument("--origen", required=True)
    resp.add_argument("--archivo", required=True)
    rest = orden.add_parser("restaurar")
    rest.add_argument("--archivo", required=True)
    rest.add_argument("--destino", required=True)
    rest.add_argument("--origen")
    rest.add_argument("--sha256")
    args = parser.parse_args(argv)
    try:
        if args.orden == "respaldar":
            salida = respaldar(args.origen, args.archivo)
        else:
            salida = restaurar(args.archivo, args.destino, args.origen, args.sha256)
    except RespaldoError as error:
        print(json.dumps({"ok": False, "error": str(error)}))
        return 1
    print(json.dumps({"ok": True, **salida}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

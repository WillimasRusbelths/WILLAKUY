"""Ensayo 3.4 aislado: SQL real y extracción controlada SOLO en esta prueba.

No acredita Mistral OCR, Groq, Render ni navegación móvil.
Ejecutar mediante probar_restauracion_piloto.ps1 en una instancia nueva.
"""

import asyncio
import hashlib
import json
import os
import subprocess
import sys
from datetime import date
from io import BytesIO
from pathlib import Path

import pytest
from pypdf import PdfWriter
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from willakuy_backend import avisos, catalogo_publicaciones, plazas, seguimientos
from willakuy_backend.db import PlazaRegistro
from willakuy_rag.recuperacion_sql import RecuperadorSql

from tecnologia.infra import respaldo
from tecnologia.infra.testing import temporary_databases

CORPUS = "restauracion-piloto-test"
HOY = date(2026, 11, 28)
ROOT = Path(__file__).resolve().parents[3]
pytestmark = pytest.mark.postgres


def publicar(url, carpeta, numero):
    escritor = PdfWriter()
    escritor.add_blank_page(width=80 + numero, height=72)
    salida = BytesIO()
    escritor.write(salida)
    pdf = salida.getvalue()
    huella = hashlib.sha256(pdf).hexdigest()
    (carpeta / f"{huella}.pdf").write_bytes(pdf)

    async def extraccion_controlada(_):
        return [
            {
                "pagina": 1,
                "texto": f"Documento sintetico. Requisito diploma {numero}.",
                "requiere_revision": False,
            },
            # Se usa un PDF de una página; no se inventa un resultado de proveedor real.
        ]

    async def operar():
        recuperador = RecuperadorSql(url, CORPUS)
        resultado = await recuperador.incorporar(
            pdf,
            documento_id="demo-respaldo",
            titulo="Documento sintetico de respaldo",
            fuente_url="https://example.org/demo-respaldo.pdf",
            extraer_paginas=extraccion_controlada,
        )
        assert resultado["estado"] == "extraida"
        for _ in range(2):
            await recuperador.publicar("demo-respaldo", huella, [1])
        return huella

    return asyncio.run(operar())


def estado(url, credenciales):
    motor = create_engine(url)
    try:
        with Session(motor) as sesion:
            identidades = [seguimientos.autenticar(sesion, c) for c in credenciales]
            assert all(identidades) and len(set(identidades)) == 2
            return {
                "plaza": plazas.detalle(sesion, HOY, "respaldo-demo").model_dump(mode="json"),
                "seguimientos": [seguimientos.listar(sesion, CORPUS, i) for i in identidades],
                "avisos": [avisos.listar(sesion, CORPUS, i) for i in identidades],
                "busqueda": asyncio.run(RecuperadorSql(url, CORPUS).buscar("diploma")),
            }
    finally:
        motor.dispose()


def comprobar_contenedor(url):
    """La DB aleatoria recién creada debe existir también en el socket del contenedor."""
    datos = make_url(url)
    consulta = subprocess.run(
        [
            "docker",
            "exec",
            os.environ["WILLAKUY_PG_CONTAINER"],
            "psql",
            "-U",
            datos.username,
            "-d",
            datos.database,
            "-Atc",
            "SELECT current_database()",
        ],
        capture_output=True,
        check=False,
        timeout=30,
    )
    assert consulta.returncode == 0
    assert consulta.stdout.decode().strip() == datos.database


def test_restauracion_piloto(tmp_path, monkeypatch):
    if os.environ.get("WILLAKUY_ENSAYO_PILOTO") != "1":
        pytest.skip("Ensayo optativo: ejecutar probar_restauracion_piloto.ps1")
    admin = make_url(os.environ["WILLAKUY_TEST_ADMIN_URL"])
    assert admin.host in {"localhost", "127.0.0.1"}, "Solo instancia local de pruebas"
    assert os.environ["WILLAKUY_PG_CONTAINER"].startswith("willakuy-respaldo-test-")
    originales = tmp_path / "originales"
    originales.mkdir()
    with temporary_databases("origen", "destino", "ocupado", "invalido") as urls:
        comprobar_contenedor(urls["origen"])
        comprobar_contenedor(urls["destino"])
        monkeypatch.setenv("DATABASE_URL", urls["origen"])
        from alembic import command
        from alembic.config import Config

        command.upgrade(Config(str(ROOT / "tecnologia/backend/alembic.ini")), "head")
        publicar(urls["origen"], originales, 1)
        motor = create_engine(urls["origen"])
        try:
            with Session(motor) as sesion:
                sesion.add(
                    PlazaRegistro(
                        id="respaldo-demo",
                        codigo="RESP-001",
                        institucion="Institucion sintetica",
                        ugel="UGEL-DEMO",
                        cargo="Cargo sintetico",
                        fecha_publicacion=HOY,
                        fecha_cierre=date(2030, 1, 1),
                        estado="VIGENTE",
                        fuente_url="https://example.org/plaza",
                        publica=True,
                    )
                )
                catalogo_publicaciones.registrar_publicacion(
                    sesion,
                    CORPUS,
                    "pub-demo",
                    "demo-respaldo",
                    tipo="Convocatoria",
                    fecha_publicacion=HOY,
                    publica=True,
                )
                sesion.commit()
                credenciales = [seguimientos.registrar_instalacion(sesion) for _ in range(2)]
                ids = [seguimientos.autenticar(sesion, c) for c in credenciales]
                for alcance in ("documento", "convocatoria"):
                    seguimientos.seguir(sesion, CORPUS, ids[0], "pub-demo", alcance)
                seguimientos.seguir(sesion, CORPUS, ids[1], "pub-demo", "documento")
                seguimientos.dejar_de_seguir(sesion, CORPUS, ids[1], "pub-demo", "documento")
            version = publicar(urls["origen"], originales, 2)
            with Session(motor) as sesion:
                historial = avisos.listar(sesion, CORPUS, ids[0])
                assert historial["total"] == 1  # doble seguimiento/publicación, un aviso
                aviso_id = historial["items"][0]["id"]
                assert avisos.marcar_leido(sesion, CORPUS, ids[1], aviso_id) is None
                avisos.marcar_leido(sesion, CORPUS, ids[0], aviso_id)
        finally:
            motor.dispose()
        antes = estado(urls["origen"], credenciales)
        assert antes["busqueda"][0]["version"] == version
        assert antes["busqueda"][0]["pagina"] == 1
        assert antes["avisos"][0]["pendientes"] == 0
        assert antes["avisos"][1]["total"] == 0
        assert len(antes["seguimientos"][0]["items"]) == 2
        assert antes["seguimientos"][1]["items"] == []
        inventario = respaldo.inventario_tablas(urls["origen"])
        copia = respaldo.respaldar(urls["origen"], tmp_path / "piloto.dump")
        with pytest.raises(respaldo.RespaldoError, match="SHA-256"):
            respaldo.restaurar(copia["archivo"], urls["destino"], sha256="0" * 64)
        assert respaldo.destino_vacio(urls["destino"])
        with pytest.raises(respaldo.RespaldoError, match="origen"):
            respaldo.restaurar(copia["archivo"], urls["origen"], origen=urls["origen"])
        basura = tmp_path / "invalido.dump"
        basura.write_bytes(b"no es un respaldo")
        with pytest.raises(respaldo.RespaldoError):
            respaldo.restaurar(basura, urls["invalido"])
        assert respaldo.destino_vacio(urls["invalido"])
        motor = create_engine(urls["ocupado"])
        try:
            with motor.begin() as conn:
                conn.execute(text("CREATE TABLE conservar (id int PRIMARY KEY)"))
                conn.execute(text("INSERT INTO conservar VALUES (7)"))
            with pytest.raises(respaldo.RespaldoError, match="vacío"):
                respaldo.restaurar(copia["archivo"], urls["ocupado"])
            with motor.connect() as conn:
                assert conn.scalar(text("SELECT id FROM conservar")) == 7
        finally:
            motor.dispose()
        restaurado = respaldo.restaurar(
            copia["archivo"],
            urls["destino"],
            origen=urls["origen"],
            sha256=copia["sha256"],
        )
        assert restaurado["alembic"] == copia["alembic"] == "0006_avisos_publicacion"
        assert respaldo.inventario_tablas(urls["destino"]) == inventario
        assert estado(urls["destino"], credenciales) == antes
        # Los originales no viven en PostgreSQL: comprobarlos como parte separada del respaldo.
        for archivo in originales.glob("*.pdf"):
            assert hashlib.sha256(archivo.read_bytes()).hexdigest() == archivo.stem
        # Probar triggers y secuencias restaurados mediante una nueva versión.
        publicar(urls["destino"], originales, 3)
        despues = estado(urls["destino"], credenciales)
        assert despues["avisos"][0]["total"] == 2
        assert despues["avisos"][0]["pendientes"] == 1
        assert despues["avisos"][1]["total"] == 0
        motor = create_engine(urls["destino"])
        try:
            with Session(motor) as sesion:
                identidad = seguimientos.autenticar(sesion, credenciales[0])
                for alcance in ("documento", "convocatoria"):
                    seguimientos.dejar_de_seguir(sesion, CORPUS, identidad, "pub-demo", alcance)
        finally:
            motor.dispose()
        publicar(urls["destino"], originales, 4)
        assert estado(urls["destino"], credenciales)["avisos"][0]["total"] == 2
        assert estado(urls["origen"], credenciales) == antes
        assert respaldo.inventario_tablas(urls["origen"]) == inventario
        evidencia = Path(os.environ["WILLAKUY_EVIDENCIA_PILOTO"])
        evidencia.write_text(
            json.dumps(
                {
                    "aprobado": True,
                    "tipo": "restauracion_local_sql_con_extraccion_controlada_solo_test",
                    "python": sys.version.split()[0],
                    "alembic": restaurado["alembic"],
                    "postgresql": restaurado["postgresql"],
                    "pgvector": restaurado["pgvector"],
                    "dump_sha256": copia["sha256"],
                    "tablas": inventario,
                    "checks": [
                        "busqueda_pagina_version_fuente",
                        "plaza_restaurada",
                        "credenciales_y_seguimientos",
                        "lectura_persistente",
                        "aislamiento",
                        "triggers_y_secuencias",
                        "aviso_deduplicado",
                        "baja_persistente",
                        "origen_conservado",
                        "hash_incorrecto_rechazado",
                        "destino_ocupado_rechazado",
                        "archivo_invalido_rechazado",
                    ],
                    "pendiente": [
                        "respaldo_remoto_Render",
                        "restauracion_de_originales_PDF",
                        "OCR_real",
                        "recorrido_HTTP_y_cliente",
                        "recuperacion_demo",
                    ],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

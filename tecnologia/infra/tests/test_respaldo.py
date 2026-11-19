import hashlib
import subprocess
from unittest.mock import patch

import pytest

from tecnologia.infra import respaldo
from tecnologia.infra.respaldo import RespaldoError

ORIGEN = "postgresql+psycopg://postgres:secreto@127.0.0.1:55432/willakuy_origen_test"
DESTINO = "postgresql+psycopg://postgres:secreto@127.0.0.1:55432/willakuy_destino_test"
META = {"postgresql": "16.16", "pgvector": "0.8.7", "alembic": "0002"}


def _ok(stdout=b""):
    return subprocess.CompletedProcess([], 0, stdout, b"")


def _error(mensaje):
    return subprocess.CompletedProcess([], 1, b"", mensaje.encode())


def _respaldo(tmp_path, contenido=b"PGDMP-prueba"):
    ruta = tmp_path / "respaldo.dump"
    ruta.write_bytes(contenido)
    return ruta


def test_usuario_y_base():
    assert respaldo._usuario_y_base(ORIGEN) == ("postgres", "willakuy_origen_test")
    with pytest.raises(RespaldoError):
        respaldo._usuario_y_base("postgresql+psycopg://postgres@127.0.0.1:55432")


def test_validar_rechaza_archivo_inexistente(tmp_path):
    with pytest.raises(RespaldoError, match="no existe"):
        respaldo.validar_archivo(tmp_path / "no-existe.dump")


def test_validar_rechaza_archivo_sin_cabecera(tmp_path):
    with pytest.raises(RespaldoError, match="formato personalizado"):
        respaldo.validar_archivo(_respaldo(tmp_path, b"esto no es un respaldo"))


def test_validar_rechaza_listado_fallido(tmp_path):
    with patch.object(respaldo, "_docker", return_value=_error("corrupto")):
        with pytest.raises(RespaldoError, match="no pudo leer"):
            respaldo.validar_archivo(_respaldo(tmp_path))


def test_respaldar_escribe_archivo_con_hash(tmp_path):
    destino = tmp_path / "salida" / "origen.dump"
    with (
        patch.object(respaldo, "metadatos", return_value=META),
        patch.object(respaldo, "_docker", return_value=_ok(b"PGDMP-contenido")),
    ):
        resultado = respaldo.respaldar(ORIGEN, destino)
    assert resultado["sha256"] == hashlib.sha256(b"PGDMP-contenido").hexdigest()
    assert resultado["origen"] == "willakuy_origen_test"
    assert resultado["pgvector"] == "0.8.7"
    assert destino.read_bytes() == b"PGDMP-contenido"
    assert not list(destino.parent.glob("*.parcial"))


def test_respaldar_rechaza_salida_invalida(tmp_path):
    destino = tmp_path / "origen.dump"
    with (
        patch.object(respaldo, "metadatos", return_value=META),
        patch.object(respaldo, "_docker", return_value=_ok(b"basura")),
    ):
        with pytest.raises(RespaldoError, match="pg_dump falló"):
            respaldo.respaldar(ORIGEN, destino)
    assert not destino.exists()


def test_restaurar_rechaza_sha256_distinto(tmp_path):
    with patch.object(respaldo, "_docker", return_value=_ok()):
        with pytest.raises(RespaldoError, match="SHA-256"):
            respaldo.restaurar(_respaldo(tmp_path), DESTINO, sha256="0" * 64)


def test_restaurar_rechaza_destino_igual_al_origen(tmp_path):
    with patch.object(respaldo, "_docker", return_value=_ok()):
        with pytest.raises(RespaldoError, match="origen"):
            respaldo.restaurar(_respaldo(tmp_path), ORIGEN, origen=ORIGEN)


def test_restaurar_rechaza_destino_ocupado_sin_restaurar(tmp_path):
    with (
        patch.object(respaldo, "destino_vacio", return_value=False),
        patch.object(respaldo, "_docker", return_value=_ok()) as docker,
    ):
        with pytest.raises(RespaldoError, match="no está vacío"):
            respaldo.restaurar(_respaldo(tmp_path), DESTINO, origen=ORIGEN)
    assert docker.call_count == 1  # solo el listado; pg_restore nunca se ejecutó


def test_restaurar_informa_reversion_si_pg_restore_falla(tmp_path):
    with (
        patch.object(respaldo, "destino_vacio", return_value=True),
        patch.object(respaldo, "_docker", side_effect=[_ok(), _error("boom")]),
    ):
        with pytest.raises(RespaldoError, match="se revirtió"):
            respaldo.restaurar(_respaldo(tmp_path), DESTINO, origen=ORIGEN)


def test_restaurar_devuelve_hash_y_metadatos(tmp_path):
    archivo = _respaldo(tmp_path)
    with (
        patch.object(respaldo, "destino_vacio", return_value=True),
        patch.object(respaldo, "metadatos", return_value=META),
        patch.object(respaldo, "_docker", return_value=_ok()),
    ):
        resultado = respaldo.restaurar(archivo, DESTINO, origen=ORIGEN)
    assert resultado["sha256"] == respaldo.sha256_de(archivo)
    assert resultado["destino"] == "willakuy_destino_test"
    assert resultado["alembic"] == "0002"

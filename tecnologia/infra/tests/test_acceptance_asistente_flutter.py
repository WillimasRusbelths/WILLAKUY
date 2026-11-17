"""Pruebas del runner del recorrido Flutter (S4 I2) sin navegador ni API reales."""

from types import SimpleNamespace

from tecnologia.infra import acceptance_asistente_flutter as af


class PaginaFalsa:
    def __init__(self, falla=False):
        self.falla = falla
        self.capturas = []

    def screenshot(self, path, full_page):
        if self.falla:
            raise RuntimeError("sin pantalla")
        self.capturas.append(path)


def test_build_ausente_bloquea_y_presente_aprueba(tmp_path):
    assert af.comprobar_build(tmp_path)["estado"] == "bloqueado"
    (tmp_path / "index.html").write_text("<html></html>", encoding="utf-8")
    assert af.comprobar_build(tmp_path)["estado"] == "aprobado"


def test_build_sin_asistente_bloquea_y_con_asistente_aprueba(tmp_path):
    (tmp_path / "main.dart.js").write_text("var a='plazas';", encoding="utf-8")
    assert af.comprobar_build_con_asistente(tmp_path)["estado"] == "bloqueado"
    (tmp_path / "main.dart.js").write_text("var a='asistente/plazas';", encoding="utf-8")
    assert af.comprobar_build_con_asistente(tmp_path)["estado"] == "aprobado"


def test_paso_aprobado_no_captura(tmp_path):
    pagina, ctx = PaginaFalsa(), SimpleNamespace(salida=tmp_path)
    resultado = af.paso("uno", lambda page, contexto: None, pagina, ctx)
    assert resultado["estado"] == "aprobado" and pagina.capturas == []


def test_paso_fallido_registra_mensaje_y_captura(tmp_path):
    def falla(page, ctx):
        raise AssertionError("falta el boton")

    pagina, ctx = PaginaFalsa(), SimpleNamespace(salida=tmp_path)
    resultado = af.paso("dos", falla, pagina, ctx)
    assert resultado["estado"] == "fallido" and "falta el boton" in resultado["detalle"]
    assert len(pagina.capturas) == 1


def test_fallo_de_captura_no_oculta_el_error(tmp_path):
    def falla(page, ctx):
        raise AssertionError("causa real")

    resultado = af.paso("tres", falla, PaginaFalsa(falla=True), SimpleNamespace(salida=tmp_path))
    assert resultado["estado"] == "fallido" and "causa real" in resultado["detalle"]


def test_publicas_solo_cuenta_post_del_asistente():
    def respuesta(url, metodo):
        return SimpleNamespace(url=url, request=SimpleNamespace(method=metodo))

    ctx = SimpleNamespace(
        respuestas=[
            respuesta("http://x" + af.RUTA, "POST"),
            respuesta("http://x" + af.RUTA, "OPTIONS"),
            respuesta("http://x/api/v1/plazas", "GET"),
        ]
    )
    assert len(af.publicas(ctx)) == 1

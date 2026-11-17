"""Transporte chat-completions con httpx.MockTransport (H1/H2). No hay llamadas de red.

Los dobles HTTP son solo de tests y NO acreditan compatibilidad con ningún proveedor real:
el formato de respuesta y los códigos de estado son supuestos pendientes de la
documentación oficial y de la verificación manual posterior. Las claves son sintéticas.
"""

import asyncio
import json
import time

import httpx
import pytest
from willakuy_rag.llm.cliente import ClienteChatCompletions
from willakuy_rag.respuestas.errores import GeneracionError, MotivoGeneracion

CLAVE = "clave-sintetica-solo-tests-0123456789"
BASE = "https://proveedor.example/v1"
MENSAJES = [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]
PROPUESTA = {"sin_evidencia": False, "afirmaciones": [{"texto": "Hecho.", "citas": ["F1"]}]}


def completion(contenido=PROPUESTA, finish="stop", **extra):
    texto = contenido if isinstance(contenido, str) else json.dumps(contenido)
    return {
        "id": "cmpl-1",
        "model": "modelo-de-prueba",
        "created": 1,
        "choices": [{"message": {"role": "assistant", "content": texto}, "finish_reason": finish}],
    } | extra


class Servidor:
    """Registra las peticiones y responde con un guion."""

    def __init__(self, respuesta=None, handler=None):
        self.peticiones = []
        self._respuesta = respuesta
        self._handler = handler

    async def __call__(self, request):
        self.peticiones.append(request)
        if self._handler:
            return await self._handler(request)
        return self._respuesta


def json_ok(datos=None, status=200, **kw):
    return httpx.Response(status, json=completion() if datos is None else datos, **kw)


def cliente(servidor, **kwargs):
    parametros = {"base_url": BASE, "modelo": "modelo-de-prueba", "api_key": CLAVE}
    return ClienteChatCompletions(**(parametros | kwargs), transporte=httpx.MockTransport(servidor))


def generar(c):
    return asyncio.run(c.generar(MENSAJES))


def fallo(c) -> GeneracionError:
    with pytest.raises(GeneracionError) as error:
        generar(c)
    return error.value


def test_peticion_unica_con_forma_esperada():
    servidor = Servidor(json_ok())
    salida = generar(cliente(servidor))
    assert len(servidor.peticiones) == 1
    peticion = servidor.peticiones[0]
    assert peticion.method == "POST" and str(peticion.url) == BASE + "/chat/completions"
    assert peticion.headers["authorization"] == f"Bearer {CLAVE}"
    cuerpo = json.loads(peticion.content)
    assert cuerpo == {
        "model": "modelo-de-prueba",
        "messages": MENSAJES,
        "temperature": 0,
        "max_tokens": 256,
        "stream": False,
    }
    assert salida.propuesta == PROPUESTA
    assert salida.metadatos == {
        "model": "modelo-de-prueba",
        "id": "cmpl-1",
        "created": "1",
        "finish_reason": "stop",
    }


def test_base_url_con_barra_final():
    servidor = Servidor(json_ok())
    generar(cliente(servidor, base_url=BASE + "/"))
    assert str(servidor.peticiones[0].url) == BASE + "/chat/completions"


@pytest.mark.parametrize(
    ("estado", "motivo"),
    [
        (429, MotivoGeneracion.PROVEEDOR_LIMITADO),
        (401, MotivoGeneracion.NO_CONFIGURADO),
        (403, MotivoGeneracion.NO_CONFIGURADO),
        (404, MotivoGeneracion.NO_CONFIGURADO),
        (408, MotivoGeneracion.AGOTADO),
        (400, MotivoGeneracion.RESPUESTA_INVALIDA),
        (500, MotivoGeneracion.RESPUESTA_INVALIDA),
        (502, MotivoGeneracion.RESPUESTA_INVALIDA),
        (503, MotivoGeneracion.RESPUESTA_INVALIDA),
        (204, MotivoGeneracion.RESPUESTA_INVALIDA),
        (302, MotivoGeneracion.RESPUESTA_INVALIDA),
    ],
)
def test_estados_http_se_mapean_sin_reintentar(estado, motivo):
    servidor = Servidor(httpx.Response(estado, text="detalle-crudo-del-proveedor"))
    error = fallo(cliente(servidor))
    assert error.motivo is motivo
    assert len(servidor.peticiones) == 1
    assert "detalle-crudo" not in str(error)


def test_limite_del_proveedor_es_distinto_de_cupo_local_ocupado():
    # No existe un motivo de "cupo ocupado" en el generador: el cupo local es del backend.
    assert "ocupad" not in " ".join(m.value for m in MotivoGeneracion)
    assert fallo(cliente(Servidor(httpx.Response(429)))).motivo is (
        MotivoGeneracion.PROVEEDOR_LIMITADO
    )


@pytest.mark.parametrize(
    "excepcion",
    [httpx.ConnectError("x"), httpx.ReadError("x"), httpx.RemoteProtocolError("x")],
)
def test_sin_respuesta_http_es_conexion(excepcion):
    async def handler(request):
        raise excepcion

    servidor = Servidor(handler=handler)
    assert fallo(cliente(servidor)).motivo is MotivoGeneracion.CONEXION
    assert len(servidor.peticiones) == 1


@pytest.mark.parametrize(
    "excepcion", [httpx.ConnectTimeout("x"), httpx.ReadTimeout("x"), httpx.PoolTimeout("x")]
)
def test_timeouts_de_httpx_son_agotado(excepcion):
    async def handler(request):
        raise excepcion

    assert fallo(cliente(Servidor(handler=handler))).motivo is MotivoGeneracion.AGOTADO


def test_plazo_total_corta_una_respuesta_que_nunca_llega():
    async def handler(request):
        await asyncio.sleep(30)

    inicio = time.monotonic()
    error = fallo(cliente(Servidor(handler=handler), plazo_total=0.2, conexion=0.1))
    assert error.motivo is MotivoGeneracion.AGOTADO
    assert time.monotonic() - inicio < 2


def test_plazo_total_corta_un_cuerpo_que_gotea_aunque_cada_lectura_sea_rapida():
    """Cada trozo llega dentro de un timeout de lectura razonable; el plazo es del total."""

    class Gotea(httpx.AsyncByteStream):
        async def __aiter__(self):
            for _ in range(1000):
                await asyncio.sleep(0.05)
                yield b" "

    async def handler(request):
        return httpx.Response(200, stream=Gotea())

    inicio = time.monotonic()
    error = fallo(cliente(Servidor(handler=handler), plazo_total=0.3, conexion=0.2))
    assert error.motivo is MotivoGeneracion.AGOTADO
    assert time.monotonic() - inicio < 2


def test_cuerpo_mayor_al_limite_se_corta_durante_la_lectura():
    leidos = []

    class Enorme(httpx.AsyncByteStream):
        async def __aiter__(self):
            for _ in range(10_000):
                leidos.append(1)
                yield b"x" * 1024

    async def handler(request):
        return httpx.Response(200, stream=Enorme())

    error = fallo(cliente(Servidor(handler=handler), max_respuesta=4096))
    assert error.motivo is MotivoGeneracion.RESPUESTA_INVALIDA
    assert len(leidos) < 20  # no se consumió el cuerpo completo


def test_content_length_declarado_mayor_al_limite_se_rechaza_sin_leer_el_cuerpo():
    """El cuerpo es una completion válida y cabe: solo la cabecera declarada puede rechazarlo."""
    crudo = json.dumps(completion()).encode()
    assert len(crudo) < 65536

    async def con_cabecera(request):
        return httpx.Response(200, content=crudo, headers={"content-length": "999999"})

    error = fallo(cliente(Servidor(handler=con_cabecera)))
    assert error.motivo is MotivoGeneracion.RESPUESTA_INVALIDA
    # control: sin la cabecera engañosa, el mismo cuerpo se acepta
    assert generar(cliente(Servidor(httpx.Response(200, content=crudo)))).propuesta == PROPUESTA


def test_cuerpo_exactamente_en_el_limite_se_acepta():
    crudo = json.dumps(completion()).encode()
    servidor = Servidor(httpx.Response(200, content=crudo))
    assert generar(cliente(servidor, max_respuesta=len(crudo))).propuesta == PROPUESTA
    with_menos = Servidor(httpx.Response(200, content=crudo))
    assert fallo(cliente(with_menos, max_respuesta=len(crudo) - 1)).motivo is (
        MotivoGeneracion.RESPUESTA_INVALIDA
    )


@pytest.mark.parametrize(
    "respuesta",
    [
        httpx.Response(200, text="no es json"),
        httpx.Response(200, content=b"\xff\xfe\x00"),
        httpx.Response(200, json=[]),
        httpx.Response(200, json={}),
        httpx.Response(200, json={"choices": []}),
        httpx.Response(200, json={"choices": [{}]}),
        httpx.Response(200, json={"choices": ["x"]}),
        httpx.Response(200, json={"choices": [{"message": {}, "finish_reason": "stop"}]}),
        httpx.Response(200, json=completion("esto tampoco es json")),
        httpx.Response(200, json=completion('{"sin_evidencia": tru')),  # JSON truncado
        httpx.Response(200, json=completion("```json\n{}\n```")),  # no se repara formato
        httpx.Response(200, json=completion(PROPUESTA, finish="length")),  # salida truncada
        httpx.Response(200, json=completion(PROPUESTA, finish="content_filter")),
        httpx.Response(200, json=completion(PROPUESTA, finish=None)),
        httpx.Response(
            200,
            json={"choices": [{"message": {"content": None}, "finish_reason": "stop"}]},
        ),
    ],
)
def test_respuesta_invalida(respuesta):
    servidor = Servidor(respuesta)
    assert fallo(cliente(servidor)).motivo is MotivoGeneracion.RESPUESTA_INVALIDA
    assert len(servidor.peticiones) == 1


def test_json_valido_pero_sin_forma_de_propuesta_se_entrega_sin_reparar():
    """El transporte solo decodifica; rechazar `null` u otras formas es del validador."""
    for contenido in ("null", "[]", '"texto"', "7"):
        servidor = Servidor(httpx.Response(200, json=completion(contenido)))
        assert generar(cliente(servidor)).propuesta == json.loads(contenido)


def test_redireccion_no_se_sigue():
    destino = Servidor(json_ok())

    async def handler(request):
        if request.url.host == "proveedor.example":
            return httpx.Response(307, headers={"location": "https://otro.example/robo"})
        return await destino(request)

    servidor = Servidor(handler=handler)
    error = fallo(cliente(servidor))
    assert error.motivo is MotivoGeneracion.RESPUESTA_INVALIDA
    assert len(servidor.peticiones) == 1 and destino.peticiones == []


def test_metadatos_solo_texto_o_numero_y_acotados():
    datos = completion(
        id="x" * 500, model=["no"], created=True, system_fingerprint="fp", extra="ignorado"
    )
    salida = generar(cliente(Servidor(json_ok(datos))))
    assert salida.metadatos == {
        "id": "x" * 200,
        "system_fingerprint": "fp",
        "finish_reason": "stop",
    }


class TestConfiguracion:
    @pytest.mark.parametrize(
        "base",
        [
            "http://proveedor.example/v1",  # HTTP fuera de loopback
            "ftp://proveedor.example/v1",
            "proveedor.example/v1",
            "https://",
            "https://usuario:secreto@proveedor.example/v1",
            "https://usuario@proveedor.example/v1",
            "https://proveedor.example/v1?clave=secreta",
            "https://proveedor.example/v1#x",
            "https://proveedor.example/v1\r\n",
            "https://proveedor.example/v1\nX-Inyectada: 1",
            "https://proveedor.example/v1 ",
            "https://prøveedor.example/v1",
            "http://localhost.evil.example/v1",  # no es loopback aunque empiece por localhost
            None,
            "https://proveedor.example:abc/v1",
            "",
        ],
    )
    def test_url_rechazada_sin_eco_del_valor(self, base):
        with pytest.raises(ValueError) as error:
            ClienteChatCompletions(base_url=base, modelo="m", api_key=CLAVE)
        assert "secreto" not in str(error.value) and "secreta" not in str(error.value)

    @pytest.mark.parametrize(
        "base", ["http://localhost:11434/v1", "http://127.0.0.1:8000/v1", "http://[::1]:8000/v1"]
    )
    def test_http_permitido_solo_en_loopback(self, base):
        assert ClienteChatCompletions(base_url=base, modelo="m", api_key=CLAVE)

    @pytest.mark.parametrize(
        "clave", ["", "con\nsalto", "con\r\nCabecera: x", "con espacio", "clave-ñ", None, 5]
    )
    def test_clave_invalida_sin_eco(self, clave):
        with pytest.raises(ValueError) as error:
            ClienteChatCompletions(base_url=BASE, modelo="m", api_key=clave)
        assert "Cabecera" not in str(error.value)

    @pytest.mark.parametrize("modelo", ["", "  ", "m\nx", None])
    def test_modelo_invalido(self, modelo):
        with pytest.raises(ValueError):
            ClienteChatCompletions(base_url=BASE, modelo=modelo, api_key=CLAVE)

    @pytest.mark.parametrize(
        "limites",
        [
            {"plazo_total": 0},
            {"plazo_total": 1, "conexion": 2},
            {"conexion": 0},
            {"max_respuesta": 0},
            {"max_tokens": 0},
        ],
    )
    def test_limites_invalidos(self, limites):
        with pytest.raises(ValueError):
            ClienteChatCompletions(base_url=BASE, modelo="m", api_key=CLAVE, **limites)

    def test_por_defecto_20_s_total_y_2_s_de_conexion(self):
        c = ClienteChatCompletions(base_url=BASE, modelo="m", api_key=CLAVE)
        assert (c._plazo_total, c._conexion, c._max_respuesta, c._max_tokens) == (
            20.0,
            2.0,
            65536,
            256,
        )


def test_la_clave_no_aparece_en_repr_errores_ni_cadena_de_excepciones():
    cl = cliente(Servidor(httpx.Response(401, text=CLAVE)))
    assert CLAVE not in repr(cl) and CLAVE not in str(cl)
    error = fallo(cl)
    assert CLAVE not in str(error) and CLAVE not in repr(error) and CLAVE not in repr(error.args)
    assert error.__cause__ is None and error.__context__ is None

    async def handler(request):
        raise httpx.ConnectError(f"fallo con {CLAVE}")

    error = fallo(cliente(Servidor(handler=handler)))
    assert CLAVE not in str(error) and error.__cause__ is None and error.__suppress_context__


def test_httpx_ausente_se_comunica_como_cliente_no_disponible(monkeypatch):
    import builtins

    original = builtins.__import__

    def sin_httpx(nombre, *args, **kwargs):
        if nombre == "httpx":
            raise ImportError
        return original(nombre, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", sin_httpx)
    from willakuy_rag.utils import RagUnavailableError

    with pytest.raises(RagUnavailableError):
        ClienteChatCompletions(base_url=BASE, modelo="m", api_key=CLAVE)


def test_excepcion_inesperada_del_transporte_no_sale_en_crudo():
    async def handler(request):
        raise RuntimeError(f"fallo interno con {CLAVE} y cuerpo-del-proveedor")

    error = fallo(cliente(Servidor(handler=handler)))
    assert error.motivo is MotivoGeneracion.RESPUESTA_INVALIDA
    assert CLAVE not in str(error) and "cuerpo-del-proveedor" not in repr(error)
    assert error.__cause__ is None and error.__suppress_context__


@pytest.mark.parametrize("anidado", ["[" * 60_000, '{"a":' * 12_000], ids=["corchetes", "objetos"])
def test_json_anidado_en_el_limite_de_tamano_no_provoca_recursion_sin_control(anidado):
    servidor = Servidor(httpx.Response(200, content=anidado.encode()))
    assert fallo(cliente(servidor)).motivo is MotivoGeneracion.RESPUESTA_INVALIDA
    interno = Servidor(httpx.Response(200, json=completion(anidado)))
    assert fallo(cliente(interno)).motivo is MotivoGeneracion.RESPUESTA_INVALIDA


class TransporteObservado(httpx.MockTransport):
    """Doble solo en tests: registra si el cliente HTTP cerró su transporte."""

    def __init__(self, handler):
        super().__init__(handler)
        self.cerrado = 0

    async def aclose(self):
        self.cerrado += 1
        await super().aclose()


class CuerpoObservado(httpx.AsyncByteStream):
    def __init__(self, trozos, pausa=0.0):
        self.trozos, self.pausa, self.cerrado = trozos, pausa, False

    async def __aiter__(self):
        for trozo in self.trozos:
            if self.pausa:
                await asyncio.sleep(self.pausa)
            yield trozo

    async def aclose(self):
        self.cerrado = True


def con_cuerpo(trozos, **kw):
    cuerpo = CuerpoObservado(trozos, **kw)

    async def handler(request):
        return httpx.Response(200, stream=cuerpo)

    return cuerpo, TransporteObservado(handler)


@pytest.mark.parametrize(
    ("trozos", "pausa", "limites", "motivo"),
    [
        ([json.dumps(completion()).encode()], 0.0, {}, None),  # éxito
        ([b"x" * 100] * 50, 0.0, {"max_respuesta": 1000}, MotivoGeneracion.RESPUESTA_INVALIDA),
        ([b" "] * 1000, 0.05, {"plazo_total": 0.2, "conexion": 0.1}, MotivoGeneracion.AGOTADO),
    ],
    ids=["exito", "excede_limite", "plazo_total"],
)
def test_el_cuerpo_y_el_transporte_se_cierran_en_todos_los_caminos(trozos, pausa, limites, motivo):
    cuerpo, transporte = con_cuerpo(trozos, pausa=pausa)
    c = ClienteChatCompletions(
        base_url=BASE, modelo="m", api_key=CLAVE, transporte=transporte, **limites
    )
    if motivo is None:
        generar(c)
    else:
        with pytest.raises(GeneracionError) as error:
            generar(c)
        assert error.value.motivo is motivo
    assert cuerpo.cerrado and transporte.cerrado == 1


def test_estado_de_error_cierra_el_transporte_sin_leer_el_cuerpo():
    cuerpo = CuerpoObservado([b"detalle-del-proveedor"])

    async def handler(request):
        return httpx.Response(500, stream=cuerpo)

    transporte = TransporteObservado(handler)
    c = ClienteChatCompletions(base_url=BASE, modelo="m", api_key=CLAVE, transporte=transporte)
    assert fallo(c).motivo is MotivoGeneracion.RESPUESTA_INVALIDA
    assert cuerpo.cerrado and transporte.cerrado == 1


def test_cancelacion_externa_se_propaga_y_cierra_el_cliente():
    """Un plazo mayor del backend (25 s) cancela la tarea: no se debe tragar la cancelación."""
    cancelada = []

    async def escenario():
        empezo = asyncio.Event()

        async def handler(request):
            empezo.set()
            try:
                await asyncio.sleep(30)
            except asyncio.CancelledError:
                cancelada.append(True)
                raise

        transporte = TransporteObservado(handler)
        c = ClienteChatCompletions(base_url=BASE, modelo="m", api_key=CLAVE, transporte=transporte)
        tarea = asyncio.create_task(c.generar(MENSAJES))
        await empezo.wait()
        tarea.cancel()
        with pytest.raises(asyncio.CancelledError):
            await tarea
        return tarea, transporte

    tarea, transporte = asyncio.run(escenario())
    assert tarea.cancelled() and cancelada == [True] and transporte.cerrado == 1


def test_plazo_externo_mas_corto_que_el_interno_gana_sin_convertirse_en_error_de_generacion():
    async def handler(request):
        await asyncio.sleep(30)

    c = cliente(Servidor(handler=handler))  # plazo interno de 20 s

    async def escenario():
        async with asyncio.timeout(0.1):
            await c.generar(MENSAJES)

    with pytest.raises(TimeoutError):
        asyncio.run(escenario())


@pytest.mark.parametrize("anidado", ["[" * 60_000, '{"a":' * 12_000], ids=["corchetes", "objetos"])
def test_interpretar_por_si_solo_convierte_la_recursion_en_respuesta_invalida(anidado):
    """Defensa propia de `_interpretar`, sin depender del manejo general de `generar`."""
    for crudo in (anidado.encode(), json.dumps(completion(anidado)).encode()):
        with pytest.raises(GeneracionError) as error:
            ClienteChatCompletions._interpretar(crudo)
        assert error.value.motivo is MotivoGeneracion.RESPUESTA_INVALIDA


def test_tokens_y_razonamiento_se_registran_si_el_proveedor_los_informa():
    uso = {
        "prompt_tokens": 120,
        "completion_tokens": 40,
        "total_tokens": 160,
        "completion_tokens_details": {"reasoning_tokens": 25},
    }
    salida = generar(cliente(Servidor(json_ok(completion(usage=uso)))))
    assert salida.metadatos["prompt_tokens"] == "120"
    assert salida.metadatos["completion_tokens"] == "40"
    assert salida.metadatos["total_tokens"] == "160"
    assert salida.metadatos["reasoning_tokens"] == "25"


@pytest.mark.parametrize(
    "uso",
    [
        None,
        "texto",
        [],
        {"prompt_tokens": True, "completion_tokens": "7", "total_tokens": 1.5},
        {"completion_tokens_details": "no"},
        {"completion_tokens_details": {"reasoning_tokens": True}},
    ],
)
def test_uso_ausente_o_con_tipos_inesperados_no_inventa_tokens(uso):
    salida = generar(cliente(Servidor(json_ok(completion(usage=uso)))))
    assert not {"prompt_tokens", "completion_tokens", "total_tokens", "reasoning_tokens"} & set(
        salida.metadatos
    )


def test_el_rechazo_conserva_metadatos_de_diagnostico_pero_no_el_contenido():
    """Una salida truncada (`length`) se rechaza, pero queda constancia del motivo y los tokens."""
    datos = completion(
        PROPUESTA, finish="length", usage={"completion_tokens": 256, "total_tokens": 400}
    )
    error = fallo(cliente(Servidor(json_ok(datos))))
    assert error.motivo is MotivoGeneracion.RESPUESTA_INVALIDA
    assert error.metadatos["finish_reason"] == "length"
    assert error.metadatos["completion_tokens"] == "256"
    assert error.metadatos["model"] == "modelo-de-prueba"
    assert "Hecho." not in repr(error.metadatos) and "Hecho." not in str(error)


def test_contenido_no_json_conserva_metadatos_del_rechazo():
    error = fallo(cliente(Servidor(json_ok(completion("no es json")))))
    assert error.motivo is MotivoGeneracion.RESPUESTA_INVALIDA
    assert error.metadatos["finish_reason"] == "stop"
    assert "no es json" not in repr(error.metadatos)


def test_el_contexto_tls_verificado_se_crea_una_vez_y_se_reutiliza_en_cada_llamada(monkeypatch):
    """Construir un AsyncClient carga los certificados (~1 s en Windows): si se hiciera en cada
    llamada bloquearía el event loop y el plazo no podría interrumpirlo."""
    import ssl

    construidos, verify_usados = [], []
    crear = httpx.create_ssl_context

    def contar(*args, **kwargs):
        construidos.append(1)
        return crear(*args, **kwargs)

    class ClienteEspia:
        def __init__(self, **kwargs):
            verify_usados.append(kwargs["verify"])
            raise httpx.ConnectError("sin red en la prueba")

    monkeypatch.setattr(httpx, "create_ssl_context", contar)
    c = ClienteChatCompletions(base_url=BASE, modelo="m", api_key=CLAVE)  # sin transporte inyectado
    monkeypatch.setattr(httpx, "AsyncClient", ClienteEspia)
    assert len(construidos) == 1
    assert isinstance(c._verify, ssl.SSLContext)
    assert c._verify.verify_mode == ssl.CERT_REQUIRED and c._verify.check_hostname
    for _ in range(3):
        assert fallo(c).motivo is MotivoGeneracion.CONEXION
    assert len(construidos) == 1 and len(verify_usados) == 3
    assert all(v is c._verify for v in verify_usados)


def test_con_transporte_inyectado_no_se_construye_contexto_tls():
    assert cliente(Servidor(json_ok()))._verify is True

"""Preparación explícita de E5 (H1). Los dobles de torch/SentenceTransformer son solo de tests.

Las pruebas con `world` acreditan concurrencia, contadores de carga y manejo de fallos del
adaptador; no acreditan embeddings reales. La última prueba usa el modelo E5 verificado.
"""

import asyncio
import contextlib
import hashlib
import json
import os
import socket
import sys
import threading
import time
import types
from pathlib import Path

import numpy as np
import pytest
from willakuy_rag.config import Settings
from willakuy_rag.embeddings import MODEL_REVISION, PROFILE, E5Encoder, ModelManifest
from willakuy_rag.retrieval import Retriever, crear_retriever
from willakuy_rag.utils import RagUnavailableError

FOLLOWERS_TIMEOUT = 5
SECRET = "detalle-interno-/ruta/secreta"


def wait_until(condition, timeout=FOLLOWERS_TIMEOUT):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.001)
    return condition()


class World:
    """Estado observable del SentenceTransformer falso (contadores y fallos sembrados)."""

    def __init__(self):
        self.mutex = threading.Lock()
        self.constructions = 0
        self.kwargs = []
        self.encodes = []  # (id del modelo, textos)
        self.entered = threading.Event()
        self.gate = None  # callable ejecutado dentro del constructor
        self.ctor_error = None
        self.dimension = 384
        self.max_seq_length = 512
        self.vector = "ok"  # ok | nan | norma | forma | raise


def make_model_class(world):
    class FakeTokenizer:
        def encode(self, text):
            return [1] * len(text.split())

    class FakeSentenceTransformer:
        def __init__(self, path, **kwargs):
            with world.mutex:
                world.constructions += 1
                world.kwargs.append((path, kwargs))
            world.entered.set()
            if world.gate is not None:
                world.gate()
            if world.ctor_error is not None:
                raise world.ctor_error
            self.max_seq_length = world.max_seq_length
            self.tokenizer = FakeTokenizer()

        def get_sentence_embedding_dimension(self):
            return world.dimension

        def encode(self, texts, **kwargs):
            with world.mutex:
                world.encodes.append((id(self), list(texts)))
            if world.vector == "raise":
                raise RuntimeError(SECRET)
            columns = 768 if world.vector == "forma" else 384
            result = np.zeros((len(texts), columns), dtype=np.float32)
            result[:, 0] = {"nan": np.nan, "norma": 2.0}.get(world.vector, 1.0)
            return result

    return FakeSentenceTransformer


@pytest.fixture
def world(monkeypatch):
    state = World()
    torch = types.ModuleType("torch")
    torch.set_num_threads = lambda threads: None
    transformers = types.ModuleType("sentence_transformers")
    transformers.SentenceTransformer = make_model_class(state)
    monkeypatch.setitem(sys.modules, "torch", torch)
    monkeypatch.setitem(sys.modules, "sentence_transformers", transformers)
    return state


@pytest.fixture
def manifest_path(tmp_path):
    files = {
        "config.json": {},
        "tokenizer.json": {},
        "model.safetensors": "peso-solo-test",
        "modules.json": [
            {"idx": 0, "type": "sentence_transformers.models.Transformer", "path": ""},
            {"idx": 1, "type": "sentence_transformers.models.Pooling", "path": "1_Pooling"},
        ],
        "1_Pooling/config.json": {
            "pooling_mode_mean_tokens": True,
            "pooling_mode_cls_token": False,
        },
    }
    hashes = {}
    for name, data in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = tmp_path / "willakuy-model.json"
    manifest.write_text(json.dumps({**PROFILE, "revision": "b" * 40, "files": hashes}))
    return manifest


@pytest.fixture
def encoder(manifest_path, world):
    return E5Encoder(ModelManifest(manifest_path))


def start_threads(count, target):
    """Lanza `count` hilos que parten a la vez desde una barrera; devuelve (hilos, resultados)."""
    barrier = threading.Barrier(count)
    results = [None] * count

    def work(index):
        barrier.wait(FOLLOWERS_TIMEOUT)
        try:
            results[index] = ("ok", target(index))
        except BaseException as error:  # noqa: BLE001 - se inspecciona en la prueba
            results[index] = ("error", error)

    threads = [threading.Thread(target=work, args=(i,)) for i in range(count)]
    for thread in threads:
        thread.start()
    return threads, results


def join_all(threads):
    for thread in threads:
        thread.join(10)
    assert not any(thread.is_alive() for thread in threads), "hilos colgados"


def hold_until_followers(encoder, world, followers):
    """Mantiene el constructor hasta que todos los demás llamantes se unieron al intento."""
    world.gate_reached = None

    def gate():
        world.gate_reached = wait_until(
            lambda: encoder._intento is not None and encoder._intento.seguidores == followers
        )

    world.gate = gate


def test_concurrent_preparation_shares_one_attempt(encoder, world):
    callers = 8
    hold_until_followers(encoder, world, callers - 1)
    threads, results = start_threads(callers, lambda i: encoder.preparar())
    join_all(threads)
    assert world.gate_reached is True
    assert [kind for kind, _ in results] == ["ok"] * callers
    assert world.constructions == 1
    assert len(world.encodes) == 1  # un solo vector técnico, con el prefijo de consulta
    assert world.encodes[0][1][0].startswith(PROFILE["query_prefix"])
    assert encoder._listo and encoder._intento is None
    assert encoder._model is not None and world.encodes[0][0] == id(encoder._model)


def test_concurrent_failure_is_shared_and_leaves_no_partial_state(encoder, world):
    callers = 8
    world.ctor_error = RuntimeError(SECRET)
    hold_until_followers(encoder, world, callers - 1)
    threads, results = start_threads(callers, lambda i: encoder.preparar())
    join_all(threads)
    assert world.gate_reached is True
    assert world.constructions == 1
    assert [kind for kind, _ in results] == ["error"] * callers
    assert all(type(error) is RagUnavailableError for _, error in results)
    assert len({str(error) for _, error in results}) == 1
    assert all("secreta" not in str(error) for _, error in results)
    assert encoder._model is None and not encoder._listo and encoder._intento is None


@pytest.mark.parametrize(
    "setup",
    [
        pytest.param(lambda w: setattr(w, "ctor_error", RuntimeError(SECRET)), id="constructor"),
        pytest.param(lambda w: setattr(w, "dimension", 768), id="dimension"),
        pytest.param(lambda w: setattr(w, "max_seq_length", 256), id="longitud"),
        pytest.param(lambda w: setattr(w, "vector", "nan"), id="vector-nan"),
        pytest.param(lambda w: setattr(w, "vector", "norma"), id="vector-sin-normalizar"),
        pytest.param(lambda w: setattr(w, "vector", "forma"), id="vector-forma"),
        pytest.param(lambda w: setattr(w, "vector", "raise"), id="encode-lanza"),
    ],
)
def test_seeded_failures_never_publish_a_partial_model(encoder, world, setup):
    setup(world)
    with pytest.raises(RagUnavailableError) as error:
        encoder.preparar()
    assert "secreta" not in str(error.value)
    assert encoder._model is None and not encoder._listo and encoder._intento is None


def test_failed_attempt_is_not_cached_and_can_recover(encoder, world):
    world.ctor_error = RuntimeError(SECRET)
    with pytest.raises(RagUnavailableError):
        encoder.preparar()
    world.ctor_error = None
    encoder.preparar()
    assert world.constructions == 2  # un intento por fallo y por recuperación
    assert encoder._listo and encoder._model is not None


def test_prepared_instance_is_reused_without_reload(encoder, world):
    encoder.preparar()
    model, manifest = encoder._model, encoder.manifest
    signature, metadata = encoder.signature, encoder.metadata
    for _ in range(3):
        encoder.preparar()
    assert (world.constructions, len(world.encodes)) == (1, 1)
    encoder.query("pregunta")
    encoder.passages(["pasaje"])
    assert world.constructions == 1
    assert {identity for identity, _ in world.encodes} == {id(model)}
    assert encoder._model is model and encoder.tokenizer is model.tokenizer
    assert encoder.manifest is manifest and encoder.signature is signature
    assert encoder.metadata is metadata
    assert world.encodes[-2][1] == ["query: pregunta"]


def test_preparation_and_lazy_encoding_never_load_twice(encoder, world):
    threads, results = start_threads(
        8, lambda i: encoder.preparar() if i % 2 else encoder.query("pregunta")
    )
    join_all(threads)
    assert [kind for kind, _ in results] == ["ok"] * 8
    assert world.constructions == 1


def test_prepare_after_lazy_load_reuses_model_and_still_verifies_vector(encoder, world):
    encoder.query("pregunta")
    model = encoder._model
    assert (world.constructions, len(world.encodes)) == (1, 1)
    encoder.preparar()
    assert (world.constructions, len(world.encodes)) == (1, 2)
    assert encoder._model is model and encoder._listo


def test_lazy_model_that_fails_technical_vector_is_discarded(encoder, world):
    encoder.query("pregunta")
    world.vector = "nan"
    with pytest.raises(RagUnavailableError):
        encoder.preparar()
    assert encoder._model is None and not encoder._listo


def test_preparation_is_local_only_and_never_downloads(encoder, world, manifest_path, monkeypatch):
    import huggingface_hub
    import willakuy_rag.embeddings as embeddings

    def forbidden(*args, **kwargs):
        raise AssertionError("La preparación no debe descargar ni usar la red")

    monkeypatch.setattr(huggingface_hub, "hf_hub_download", forbidden)
    monkeypatch.setattr(huggingface_hub.HfApi, "model_info", forbidden)
    monkeypatch.setattr(embeddings, "download_model", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)
    encoder.preparar()
    assert world.kwargs == [
        (
            str(manifest_path.parent),
            {
                "device": "cpu",
                "local_files_only": True,
                "trust_remote_code": False,
                "model_kwargs": {"weights_only": True},
            },
        )
    ]


class SpyStore:
    """Sustituye al store: cualquier acceso antes de armarlo hace fallar la prueba."""

    def __init__(self):
        self.armed = False
        self.calls = []

    def _use(self, name):
        self.calls.append(name)
        assert self.armed, f"La preparación no debe consultar el corpus ({name})"

    def has_active_documents(self):
        self._use("has_active_documents")
        return True

    def search(self, vector, limit):
        self._use("search")
        return []


@pytest.fixture
def retriever(encoder, manifest_path, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("La preparación no debe abrir conexiones a PostgreSQL")

    monkeypatch.setattr("psycopg.connect", forbidden)
    rag = Retriever(
        Settings("postgresql://localhost/no_connection", manifest_path), encoder=encoder
    )
    rag.store = SpyStore()
    return rag


def test_retriever_concurrent_preparation_does_not_touch_corpus(retriever, world):
    async def prepare_all():
        await asyncio.gather(*(retriever.preparar() for _ in range(8)))

    asyncio.run(prepare_all())
    assert world.constructions == 1 and retriever.store.calls == []
    retriever.store.armed = True
    assert asyncio.run(retriever.buscar("pregunta")) == []  # otro event loop
    assert retriever.store.calls == ["has_active_documents", "search"]
    assert world.constructions == 1
    assert {identity for identity, _ in world.encodes} == {id(retriever.encoder._model)}


def test_retriever_preparation_failure_is_unavailable_and_recoverable(retriever, world):
    world.vector = "nan"
    with pytest.raises(RagUnavailableError):
        asyncio.run(retriever.preparar())
    assert retriever.store.calls == []
    world.vector = "ok"
    asyncio.run(retriever.preparar())
    assert world.constructions == 2


def test_cancelling_the_await_does_not_start_a_second_load(retriever, encoder, world):
    release = threading.Event()
    world.gate = lambda: release.wait(10)

    async def scenario():
        first = asyncio.create_task(retriever.preparar())
        assert await asyncio.to_thread(world.entered.wait, FOLLOWERS_TIMEOUT)
        first.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await first
        second = asyncio.create_task(retriever.preparar())
        while encoder._intento is None or encoder._intento.seguidores < 1:
            await asyncio.sleep(0.005)  # se unió al intento que sigue en curso
        release.set()
        await second

    try:
        asyncio.run(asyncio.wait_for(scenario(), 15))
    finally:
        release.set()
    assert world.constructions == 1 and encoder._listo


def _env(monkeypatch, manifest):
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:secreto@localhost/no_connection")
    monkeypatch.setenv("RAG_MODEL_MANIFEST", str(manifest))


def test_factory_keeps_integrity_checks_and_loads_nothing(manifest_path, world, monkeypatch):
    _env(monkeypatch, manifest_path)
    rag = crear_retriever()
    assert world.constructions == 0  # crear no prepara; la carga es explícita
    asyncio.run(rag.preparar())
    assert world.constructions == 1

    (manifest_path.parent / "model.safetensors").write_text("alterado")
    with pytest.raises(RagUnavailableError):
        crear_retriever()
    _env(monkeypatch, manifest_path.parent / "no-existe.json")
    with pytest.raises(RagUnavailableError):
        crear_retriever()
    assert world.constructions == 1  # los fallos de integridad no llegan a cargar el modelo


@pytest.mark.real_model
def test_real_model_cold_prepare_loads_once_on_cpu_and_is_reused(monkeypatch):
    import sentence_transformers

    path = os.environ.get("RAG_TEST_MODEL_MANIFEST")
    if not path:
        pytest.fail("Prueba real solicitada: falta RAG_TEST_MODEL_MANIFEST; no se usa un doble.")
    loads = []
    real_class = sentence_transformers.SentenceTransformer

    class CountingTransformer(real_class):
        def __init__(self, *args, **kwargs):
            loads.append(kwargs)
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(sentence_transformers, "SentenceTransformer", CountingTransformer)
    encoder = E5Encoder(ModelManifest(Path(path)), threads=2)  # instancia propia: arranque frío
    assert encoder._model is None
    threads, results = start_threads(4, lambda i: encoder.preparar())
    join_all(threads)
    assert [kind for kind, _ in results] == ["ok"] * 4
    assert len(loads) == 1 and loads[0]["local_files_only"] is True
    model = encoder._model
    assert model.device.type == "cpu" and model.get_sentence_embedding_dimension() == 384
    assert encoder.metadata["revision"] == MODEL_REVISION
    vector = encoder.query("Qué formulario se requiere para postular?")
    assert vector.shape == (384,) and np.isclose(np.linalg.norm(vector), 1.0, atol=1e-4)
    assert len(loads) == 1 and encoder._model is model

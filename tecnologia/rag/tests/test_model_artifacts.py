"""Integridad y errores del adaptador; estos tests no acreditan embeddings reales."""

import asyncio
import hashlib
import json
from types import SimpleNamespace

import numpy as np
import pytest
from willakuy_rag.embeddings import PROFILE, E5Encoder, ModelManifest, download_model
from willakuy_rag.utils import RagUnavailableError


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


def test_manifest_detects_altered_weight(manifest_path):
    assert len(ModelManifest(manifest_path).signature) == 64
    (manifest_path.parent / "model.safetensors").write_text("alterado")
    with pytest.raises(RagUnavailableError):
        ModelManifest(manifest_path)


@pytest.mark.parametrize(
    "field,value",
    [("dimension", 768), ("normalize", False), ("revision", "main"), ("model_id", "otro/modelo")],
)
def test_manifest_rejects_incompatible_profile(manifest_path, field, value):
    data = json.loads(manifest_path.read_text())
    data[field] = value
    manifest_path.write_text(json.dumps(data))
    with pytest.raises(RagUnavailableError):
        ModelManifest(manifest_path)


def test_manifest_rejects_external_module_path_even_with_valid_hash(manifest_path):
    path = manifest_path.parent / "modules.json"
    modules = json.loads(path.read_text())
    modules[0]["path"] = "../../externo"
    path.write_text(json.dumps(modules))
    data = json.loads(manifest_path.read_text())
    data["files"]["modules.json"] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(data))
    with pytest.raises(RagUnavailableError):
        ModelManifest(manifest_path)


def test_download_reuses_verified_revision_offline_and_protects_previous(manifest_path):
    assert download_model(manifest_path.parent) == manifest_path
    with pytest.raises(RagUnavailableError):
        download_model(manifest_path.parent, "c" * 40)
    assert ModelManifest(manifest_path).data["revision"] == "b" * 40


@pytest.mark.parametrize("corrupt", [False, True])
def test_download_pins_all_files_verifies_upstream_hash_and_publishes_atomically(
    manifest_path, tmp_path, monkeypatch, corrupt
):
    import shutil

    import huggingface_hub
    import willakuy_rag.embeddings as embeddings

    source = manifest_path.parent
    data = json.loads(manifest_path.read_text())
    siblings = [
        SimpleNamespace(rfilename=name, lfs=SimpleNamespace(sha256=digest), blob_id=None)
        for name, digest in data["files"].items()
    ]
    info = SimpleNamespace(sha="b" * 40, card_data={"license": "mit"}, siblings=siblings)
    monkeypatch.setattr(embeddings, "MODEL_REVISION", "b" * 40)
    monkeypatch.setattr(huggingface_hub.HfApi, "model_info", lambda *a, **kw: info)
    revisions = []

    def download(repo, filename, *, revision, local_dir):
        revisions.append(revision)
        target = local_dir / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / filename, target)
        if corrupt and filename == "model.safetensors":
            target.write_text("descarga alterada")
        return str(target)

    monkeypatch.setattr(huggingface_hub, "hf_hub_download", download)
    destination = tmp_path / "nuevo-modelo"
    if corrupt:
        with pytest.raises(RagUnavailableError):
            download_model(destination)
        assert not destination.exists()
    else:
        downloaded = download_model(destination)
        assert ModelManifest(downloaded).signature == ModelManifest(manifest_path).signature
    assert revisions and set(revisions) == {"b" * 40}


@pytest.mark.parametrize("failure", ["dimension", "not_normalized", "nan", "exception"])
def test_encoder_rejects_invalid_vectors_and_applies_e5_prefix(manifest_path, failure):
    seen = []

    def encode(texts, **kwargs):
        seen.extend(texts)
        if failure == "exception":
            raise RuntimeError("detalle interno que no debe propagarse")
        result = np.zeros((len(texts), 768 if failure == "dimension" else 384))
        result[:, 0] = np.nan if failure == "nan" else 2
        return result

    encoder = E5Encoder(ModelManifest(manifest_path))
    encoder._model = SimpleNamespace(
        tokenizer=SimpleNamespace(encode=lambda text: [1]), encode=encode
    )
    with pytest.raises(RagUnavailableError) as error:
        encoder.query("pregunta")
    assert seen == ["query: pregunta"]
    assert "detalle interno" not in str(error.value)


class SpyEncoder:
    """Doble solo de tests: cualquier uso del modelo durante la comprobación es un fallo."""

    signature = "a" * 64
    metadata = {"tipo": "doble_solo_tests", "dimension": 384}

    def __init__(self):
        self.calls = []

    @property
    def tokenizer(self):
        self.calls.append("tokenizer")
        raise AssertionError("La comprobación documental no debe usar el tokenizador")

    def query(self, text):
        self.calls.append("query")
        raise AssertionError("La comprobación documental no debe codificar")

    def passages(self, texts):
        self.calls.append("passages")
        raise AssertionError("La comprobación documental no debe codificar")


class FakeConnection:
    """Conexión de lectura que registra el SQL y responde la fila de rag_corpus sembrada."""

    def __init__(self, corpus_row=None, missing_table=None):
        self.corpus_row = corpus_row
        self.missing_table = missing_table
        self.statements = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, statement, params=None):
        import psycopg

        self.statements.append(statement)
        if self.missing_table and f"FROM {self.missing_table} " in statement + " ":
            raise psycopg.errors.UndefinedTable(f'relation "{self.missing_table}" does not exist')
        row = self.corpus_row if "FROM rag_corpus" in statement else None
        return SimpleNamespace(fetchone=lambda: row)


@pytest.fixture
def availability(tmp_path, monkeypatch):
    """Retriever con encoder espía y psycopg/pgvector sustituidos; no hay DB real."""
    from willakuy_rag.config import Settings
    from willakuy_rag.retrieval import Retriever

    def build(corpus_row=None, missing_table=None):
        connection = FakeConnection(corpus_row, missing_table)
        monkeypatch.setattr("psycopg.connect", lambda *args, **kwargs: connection)
        monkeypatch.setattr("willakuy_rag.vectordb.register_vector", lambda conn: None)
        encoder = SpyEncoder()
        settings = Settings("postgresql://user:secreto@localhost/no_connection", tmp_path)
        return Retriever(settings, encoder=encoder), encoder, connection

    return build


def test_absent_manifest_or_artifact_keeps_failing(manifest_path):
    with pytest.raises(RagUnavailableError):
        ModelManifest(manifest_path.parent / "no-existe.json")
    (manifest_path.parent / "tokenizer.json").unlink()
    with pytest.raises(RagUnavailableError):
        ModelManifest(manifest_path)


def test_factory_rejects_bad_manifest_before_any_database_connection(manifest_path, monkeypatch):
    from willakuy_rag.retrieval import crear_retriever

    connections = []
    monkeypatch.setattr("psycopg.connect", lambda *args, **kwargs: connections.append(args))
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:secreto@localhost/no_connection")
    monkeypatch.setenv("RAG_MODEL_MANIFEST", str(manifest_path))
    (manifest_path.parent / "model.safetensors").write_text("alterado")
    with pytest.raises(RagUnavailableError):
        crear_retriever()
    monkeypatch.setenv("RAG_MODEL_MANIFEST", str(manifest_path.parent / "no-existe.json"))
    with pytest.raises(RagUnavailableError):
        crear_retriever()
    assert connections == []


def test_availability_translates_connection_errors_without_secrets(availability, monkeypatch):
    import psycopg

    rag, encoder, _ = availability()

    def refuse(*args, **kwargs):
        raise psycopg.OperationalError("connection failed: password=secreto host=interno")

    monkeypatch.setattr("psycopg.connect", refuse)
    with pytest.raises(RagUnavailableError) as error:
        asyncio.run(rag.comprobar_disponibilidad())
    assert "secreto" not in str(error.value) and "interno" not in str(error.value)
    assert encoder.calls == []


def test_availability_translates_missing_vector_extension(availability, monkeypatch):
    import psycopg

    rag, encoder, _ = availability()

    def missing_extension(conn):
        raise psycopg.ProgrammingError("vector type not found in the database")

    monkeypatch.setattr("willakuy_rag.vectordb.register_vector", missing_extension)
    with pytest.raises(RagUnavailableError):
        asyncio.run(rag.comprobar_disponibilidad())
    assert encoder.calls == []


def test_availability_empty_corpus_is_available_with_read_only_probes(availability):
    rag, encoder, connection = availability(corpus_row=None)
    assert asyncio.run(rag.comprobar_disponibilidad()) is None
    assert all(s.lstrip().upper().startswith("SELECT") for s in connection.statements)
    probed = " ".join(connection.statements)
    assert all(t in probed for t in ("rag_corpus", "rag_documento", "rag_fragmento"))
    assert encoder.calls == []


@pytest.mark.parametrize("table", ["rag_corpus", "rag_documento", "rag_fragmento"])
def test_availability_detects_each_missing_documentary_table(availability, table):
    rag, encoder, connection = availability(missing_table=table)
    with pytest.raises(RagUnavailableError) as error:
        asyncio.run(rag.comprobar_disponibilidad())
    assert table not in str(error.value)  # mensaje fijo, sin detalles de la DB
    assert any(f"FROM {table}" in s for s in connection.statements)  # la tabla sí fue sondeada
    assert encoder.calls == []


@pytest.mark.parametrize(
    "row",
    [
        {"modelo_firma": "b" * 64, "dimension": 384},
        {"modelo_firma": "a" * 64, "dimension": 768},
    ],
    ids=["firma", "dimension"],
)
def test_availability_rejects_incompatible_corpus_configuration(availability, row):
    rag, encoder, _ = availability(corpus_row=row)
    with pytest.raises(RagUnavailableError):
        asyncio.run(rag.comprobar_disponibilidad())
    assert encoder.calls == []


def test_availability_runs_off_the_event_loop_thread_and_only_uses_the_store(tmp_path):
    import threading

    from willakuy_rag.config import Settings
    from willakuy_rag.retrieval import Retriever

    seen = []

    class FakeStore:
        def check_available(self):
            seen.append(threading.current_thread())

    encoder = SpyEncoder()
    rag = Retriever(Settings("postgresql://localhost/no_connection", tmp_path), encoder=encoder)
    rag.store = FakeStore()
    asyncio.run(rag.comprobar_disponibilidad())
    assert seen and seen[0] is not threading.current_thread() and encoder.calls == []

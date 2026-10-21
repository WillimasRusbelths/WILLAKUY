"""Integridad y errores del adaptador; estos tests no acreditan embeddings reales."""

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

"""E5 real en CPU. Los artefactos se descargan explícitamente y se verifican al cargar."""

import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from threading import Lock

import numpy as np

from willakuy_rag.utils import RagUnavailableError

_PINNED = json.loads(Path(__file__).with_name("model.json").read_text(encoding="utf-8"))
MODEL_ID = _PINNED["model_id"]
MODEL_REVISION = _PINNED["revision"]
PROFILE = {key: value for key, value in _PINNED.items() if key != "revision"}


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _public_model_permissions(manifest):
    """Pesos públicos legibles por el usuario sin privilegios del contenedor."""
    names = {
        "config.json",
        "modules.json",
        "sentence_bert_config.json",
        "tokenizer.json",
        "tokenizer_config.json",
        "special_tokens_map.json",
        "sentencepiece.bpe.model",
        "1_Pooling/config.json",
        "model.safetensors",
        "pytorch_model.bin",
    }
    root = manifest.path.parent
    root.chmod(0o755)
    for name in manifest.files.keys() & names:
        artifact = root / name
        artifact.chmod(0o644)
        artifact.parent.chmod(0o755)
    manifest.path.chmod(0o644)


class ModelManifest:
    def __init__(self, path: Path):
        try:
            self.path = Path(path)
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
            if any(self.data.get(key) != value for key, value in PROFILE.items()):
                raise ValueError
            if not re.fullmatch(r"[a-f0-9]{40}", self.data["revision"]):
                raise ValueError
            self.files = self.data["files"]
            if not isinstance(self.files, dict) or not self.files:
                raise ValueError
            required = {"config.json", "tokenizer.json", "modules.json", "1_Pooling/config.json"}
            if not required.issubset(self.files) or not (
                {"model.safetensors", "pytorch_model.bin"} & self.files.keys()
            ):
                raise ValueError
            base = self.path.parent.resolve()
            for name, digest in self.files.items():
                rel = PurePosixPath(name)
                if (
                    rel.is_absolute()
                    or ".." in rel.parts
                    or not re.fullmatch(r"[a-f0-9]{64}", digest)
                ):
                    raise ValueError
                artifact = (base / name).resolve()
                if not artifact.is_relative_to(base) or file_sha256(artifact) != digest:
                    raise ValueError
            modules = json.loads((base / "modules.json").read_text())
            allowed = {
                "sentence_transformers.models.Transformer",
                "sentence_transformers.models.Pooling",
                "sentence_transformers.models.Normalize",
            }
            if (
                not modules
                or any(m["type"] not in allowed for m in modules)
                or [(m["type"].rsplit(".", 1)[-1], m["path"]) for m in modules]
                not in [
                    [("Transformer", ""), ("Pooling", "1_Pooling")],
                    [("Transformer", ""), ("Pooling", "1_Pooling"), ("Normalize", "2_Normalize")],
                ]
            ):
                raise ValueError
            pooling = json.loads((base / "1_Pooling/config.json").read_text())
            if not pooling.get("pooling_mode_mean_tokens") or any(
                enabled
                for key, enabled in pooling.items()
                if key.startswith("pooling_mode_") and key != "pooling_mode_mean_tokens"
            ):
                raise ValueError
            payload = {key: self.data[key] for key in [*PROFILE, "revision", "files"]}
            self.signature = hashlib.sha256(
                json.dumps(payload, sort_keys=True).encode()
            ).hexdigest()
        except Exception:
            raise RagUnavailableError(
                "Modelo ausente, incompatible o con artefactos alterados."
            ) from None


def download_model(destination: Path, revision: str | None = None) -> Path:
    """Descarga la revisión versionada; todos sus archivos se verifican antes de publicar."""
    from huggingface_hub import HfApi, hf_hub_download

    if revision is not None and not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("La revisión debe ser un SHA de 40 caracteres.")
    try:
        destination = Path(destination)
        manifest_path = destination / "willakuy-model.json"
        if manifest_path.exists():
            manifest = ModelManifest(manifest_path)
            if revision is not None and manifest.data["revision"] != revision:
                raise ValueError("Use otro directorio para otra revisión.")
            _public_model_permissions(manifest)
            return manifest_path
        if destination.exists() and any(destination.iterdir()):
            raise ValueError("El destino debe estar vacío para conservar archivos previos.")
        info = HfApi().model_info(
            MODEL_ID, revision=revision or MODEL_REVISION, files_metadata=True
        )
        sha = info.sha
        if not re.fullmatch(r"[a-f0-9]{40}", sha) or sha != (revision or MODEL_REVISION):
            raise ValueError
        if str(info.card_data.get("license", "")).lower() != "mit":
            raise ValueError
        siblings = {file.rfilename: file for file in info.siblings}
        names = [
            "config.json",
            "modules.json",
            "sentence_bert_config.json",
            "tokenizer.json",
            "tokenizer_config.json",
            "special_tokens_map.json",
            "sentencepiece.bpe.model",
            "1_Pooling/config.json",
        ]
        names = [name for name in names if name in siblings]
        names.append(
            "model.safetensors" if "model.safetensors" in siblings else "pytorch_model.bin"
        )
        destination.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=".willakuy-model-", dir=destination.parent) as temporary:
            bundle = Path(temporary) / "artifacts"
            bundle.mkdir()
            hashes = {}
            for name in names:
                path = Path(hf_hub_download(MODEL_ID, name, revision=sha, local_dir=bundle))
                digest = file_sha256(path)
                upstream = siblings[name]
                if upstream.lfs:
                    if digest != upstream.lfs.sha256:
                        raise ValueError
                elif upstream.blob_id:
                    content = path.read_bytes()
                    git_blob = hashlib.sha1(
                        b"blob " + str(len(content)).encode() + b"\0" + content
                    ).hexdigest()
                    if git_blob != upstream.blob_id:
                        raise ValueError
                else:
                    raise ValueError
                hashes[name] = digest
            data = {**PROFILE, "revision": sha, "files": hashes}
            manifest = bundle / "willakuy-model.json"
            manifest.write_text(
                json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            _public_model_permissions(ModelManifest(manifest))
            bundle.replace(destination)
        return manifest_path
    except Exception:
        raise RagUnavailableError(
            "No se pudo descargar y verificar el modelo público E5."
        ) from None


class E5Encoder:
    def __init__(self, manifest: ModelManifest, *, threads: int = 2):
        self.manifest = manifest
        self.signature = manifest.signature
        self.metadata = {key: manifest.data[key] for key in [*PROFILE, "revision"]}
        self._threads = threads
        self._model = None
        self._lock = Lock()

    def _load(self):
        if self._model is None:
            import torch
            from sentence_transformers import SentenceTransformer

            torch.set_num_threads(self._threads)
            self._model = SentenceTransformer(
                str(self.manifest.path.parent),
                device="cpu",
                local_files_only=True,
                trust_remote_code=False,
                model_kwargs={"weights_only": True},
            )
            if (
                self._model.get_sentence_embedding_dimension() != 384
                or self._model.max_seq_length != 512
            ):
                self._model = None
                raise RagUnavailableError("La dimensión o longitud del modelo es incompatible.")
        return self._model

    @property
    def tokenizer(self):
        try:
            with self._lock:
                return self._load().tokenizer
        except Exception:
            raise RagUnavailableError("No se pudo cargar el tokenizador E5 verificado.") from None

    def _encode(self, texts: list[str], prefix: str) -> np.ndarray:
        try:
            with self._lock:
                model = self._load()
                inputs = [prefix + text for text in texts]
                if any(len(model.tokenizer.encode(text)) > 512 for text in inputs):
                    raise RagUnavailableError(
                        "El texto excede el presupuesto de tokens del modelo."
                    )
                vectors = model.encode(
                    inputs,
                    batch_size=8,
                    normalize_embeddings=True,
                    convert_to_numpy=True,
                    show_progress_bar=False,
                )
            vectors = np.asarray(vectors, dtype=np.float32)
            if vectors.shape != (len(texts), 384) or not np.isfinite(vectors).all():
                raise ValueError
            if not np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-4):
                raise ValueError
            return vectors
        except Exception:
            raise RagUnavailableError("No se pudieron generar embeddings E5 reales.") from None

    def passages(self, texts: list[str]) -> np.ndarray:
        return self._encode(texts, PROFILE["passage_prefix"])

    def query(self, text: str) -> np.ndarray:
        return self._encode([text], PROFILE["query_prefix"])[0]

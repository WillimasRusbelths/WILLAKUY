"""Verifica el perfil E5 desde el contenedor de API del ensayo interno."""

import json
import os
from pathlib import Path

from willakuy_rag.embeddings import MODEL_REVISION, ModelManifest, file_sha256
from willakuy_rag.utils import RagUnavailableError


def verificar_perfil(manifiesto: Path) -> dict:
    offline = {
        variable: os.environ.get(variable) == "1"
        for variable in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE")
    }
    solo_lectura = bool(os.statvfs(manifiesto.parent).f_flag & os.ST_RDONLY)
    resultado = {"offline": offline, "montaje_solo_lectura": solo_lectura, "apto": False}
    try:
        modelo = ModelManifest(manifiesto)
    except RagUnavailableError:
        return {**resultado, "diagnostico": "manifiesto_invalido"}

    revision = modelo.data["revision"]
    return {
        **resultado,
        "modelo": modelo.data["model_id"],
        "revision": revision,
        "dimension": modelo.data["dimension"],
        "manifiesto_sha256": file_sha256(manifiesto),
        "revision_fijada": revision == MODEL_REVISION,
        "apto": revision == MODEL_REVISION and solo_lectura and all(offline.values()),
    }


def main():
    manifiesto = Path(os.environ["RAG_MODEL_MANIFEST"])
    resultado = verificar_perfil(manifiesto)
    print(json.dumps(resultado, ensure_ascii=False))
    return 0 if resultado["apto"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

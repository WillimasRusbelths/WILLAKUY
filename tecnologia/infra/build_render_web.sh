#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export CI=true
export FLUTTER_SUPPRESS_ANALYTICS=true

python3 - <<'PY'
import os
from urllib.parse import urlsplit

raw = os.environ.get("API_BASE_URL", "")
try:
    url = urlsplit(raw)
    valid = (
        url.scheme == "https"
        and bool(url.hostname)
        and url.username is None
        and url.password is None
        and url.path == ""
        and not url.query
        and not url.fragment
        and not any(c.isspace() for c in raw)
    )
    url.port
except ValueError:
    valid = False
if not valid:
    raise SystemExit("Configure API_BASE_URL como origen HTTPS, sin ruta ni credenciales.")
PY

VERSION="$(tr -d '\r\n' < "$ROOT/tecnologia/app/.flutter-version")"
[[ "$VERSION" == "3.35.7" ]] || {
    echo "Version Flutter inesperada." >&2
    exit 1
}
[[ "$(uname -s)" == "Linux" && "$(uname -m)" == "x86_64" ]] || {
    echo "Este script requiere Linux x86_64." >&2
    exit 1
}

BUILD_TMP="$(mktemp -d)"
trap 'rm -rf -- "$BUILD_TMP"' EXIT
BASE="https://storage.googleapis.com/flutter_infra_release/releases"
ARCHIVE="stable/linux/flutter_linux_${VERSION}-stable.tar.xz"

curl --fail --silent --show-error --retry 3 \
    "$BASE/releases_linux.json" -o "$BUILD_TMP/releases.json"

SHA="$(python3 - "$BUILD_TMP/releases.json" "$ARCHIVE" <<'PY'
import json
import re
import sys

with open(sys.argv[1], encoding="utf-8") as stream:
    releases = json.load(stream)["releases"]
matches = [
    item for item in releases
    if item["archive"] == sys.argv[2]
    and item["version"] == "3.35.7"
    and item["channel"] == "stable"
]
if len(matches) != 1:
    raise SystemExit("No se encontro una version oficial unica.")
checksum = matches[0]["sha256"]
if not re.fullmatch(r"[a-fA-F0-9]{64}", checksum):
    raise SystemExit("Checksum oficial invalido.")
print(checksum)
PY
)"

curl --fail --silent --show-error --retry 3 \
    "$BASE/$ARCHIVE" -o "$BUILD_TMP/flutter.tar.xz"
printf '%s  %s\n' "$SHA" "$BUILD_TMP/flutter.tar.xz" | sha256sum --check -
tar --no-same-owner -xf "$BUILD_TMP/flutter.tar.xz" -C "$BUILD_TMP"

export PATH="$BUILD_TMP/flutter/bin:$PATH"
cd "$ROOT/tecnologia/app"
flutter --version
flutter pub get --enforce-lockfile
flutter build web --no-pub --release --no-web-resources-cdn \
    "--dart-define=API_BASE_URL=$API_BASE_URL"

# Publicar exclusivamente los PDF sinteticos del piloto.
python3 - <<'PY_CORPUS'
import hashlib
import json
from pathlib import Path

origen = Path("../rag/tests/fixtures/piloto-nube-12")
destino = Path("build/web/fixtures/piloto-nube-12")
nombres = ("cronograma.pdf", "resolucion.pdf", "plazas.pdf", "fe-erratas.pdf")
inventario = json.loads((origen / "inventario.json").read_text(encoding="utf-8"))
documentos = {d["archivo"]: d for d in inventario["documentos"]}
verificados = {}

for nombre in nombres:
    datos = (origen / nombre).read_bytes()
    if hashlib.sha256(datos).hexdigest() != documentos[nombre]["sha256"]:
        raise SystemExit(f"Hash incorrecto: {nombre}")
    verificados[nombre] = datos

destino.mkdir(parents=True, exist_ok=True)
for nombre, datos in verificados.items():
    (destino / nombre).write_bytes(datos)
    print(f"PDF sintetico preparado: {nombre}")

origen_avisos = origen.parent / "ensayo-avisos"
destino_avisos = destino.parent / "ensayo-avisos"
huellas = json.loads((origen_avisos / "sha256.json").read_text(encoding="utf-8"))
destino_avisos.mkdir(parents=True, exist_ok=True)
for nombre in ("base.pdf", "actualizacion.pdf"):
    datos = (origen_avisos / nombre).read_bytes()
    if hashlib.sha256(datos).hexdigest() != huellas[nombre]:
        raise SystemExit(f"Hash incorrecto para el ensayo de avisos: {nombre}")
    (destino_avisos / nombre).write_bytes(datos)
    print(f"PDF de ensayo de avisos preparado: {nombre}")
PY_CORPUS

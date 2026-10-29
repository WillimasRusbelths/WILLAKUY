"""API real con reloj fijo para la muestra sintética, únicamente en aceptación."""

import os
from datetime import date

from sqlalchemy.engine import make_url
from willakuy_backend.api import create_app
from willakuy_backend.plazas import hoy_lima

if not make_url(os.environ["DATABASE_URL"]).database.endswith("_test"):
    raise RuntimeError("El servidor de aceptación solo permite bases terminadas en _test.")

if directory := os.environ.get("WILLAKUY_ACCEPTANCE_DIR"):
    from tecnologia.infra.tests.telemetry import install

    install(directory)

app = create_app()
app.dependency_overrides[hoy_lima] = lambda: date(2030, 1, 15)

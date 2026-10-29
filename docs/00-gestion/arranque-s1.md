# Arranque integrado de WILLAKUY

Desde la raíz del clon. Python 3.12, uv 0.12.23, Flutter 3.35.7 / Dart 3.9.2,
Docker con Compose v2 y Node >=20.19.0 para OpenSpec 1.14.1. Un monolito API con
RAG local, PostgreSQL 16/pgvector y cliente web; no hay un microservicio RAG.

## Instalar y comprobar

```bash
uv sync --locked --all-packages --group acceptance
uv run --no-sync ruff check tecnologia
uv run --no-sync ruff format --check tecnologia
uv run --no-sync pytest -m 'not postgres and not real_model' -q
```

Hay un único `uv.lock` en la raíz. Los dos paquetes se instalan en el mismo
entorno; no copiar fuentes ni modificar `sys.path`. Los comandos de esta guía
sustituyen los pasos de instalación aislada de las entregas originales.

## Descargar el modelo y preparar configuración

Los pesos permanecen fuera de Git. La revisión E5 está fijada en
`tecnologia/rag/src/willakuy_rag/embeddings/model.json`. La descarga verifica los
hashes upstream; el manifiesto resultante vuelve a verificarse al cargar.

```bash
export HF_HOME="$HOME/.cache/huggingface"
export HF_HUB_DISABLE_XET=1
export HF_HUB_VERBOSITY=error
uv run --no-sync willakuy-rag descargar-modelo --destino "$HOME/.cache/willakuy/e5"
cp tecnologia/infra/.env.example tecnologia/infra/.env
```

Editar `.env` para que `RAG_MODEL_DIR` señale el directorio absoluto que contiene
`willakuy-model.json`. La configuración de ejemplo es local y sintética. Las
contraseñas usadas en URLs deben estar codificadas como componentes de URL.
No subir `.env`, pesos, cachés ni bases de datos al repositorio.

En Codex cloud, usar directorios escribibles bajo `/workspace/.cache` en lugar
del home: `HF_HOME=/workspace/.cache/huggingface` y modelo en
`/workspace/.cache/willakuy/models/e5`. La red necesita `huggingface.co` y los
servidores CDN a los que redirige, incluido `us.aws.cdn.hf.co`.

## Iniciar DB, migraciones y API

```bash
docker compose --env-file tecnologia/infra/.env -f tecnologia/infra/compose.yaml build migrate
docker compose --env-file tecnologia/infra/.env -f tecnologia/infra/compose.yaml up -d --wait db
docker compose --env-file tecnologia/infra/.env -f tecnologia/infra/compose.yaml run --rm migrate
docker compose --env-file tecnologia/infra/.env -f tecnologia/infra/compose.yaml up -d --wait api
```

La migración es un paso explícito previo a la API. `migrate` usa el perfil de
herramientas y se elimina al terminar; evita mantener dos copias de la imagen
API en ejecución. Los datos SQL se conservan en el volumen del proyecto.
El paquete RAG no crea tablas al consultar. Alembic aplica `0001_plazas` y
`0002_corpus_rag`; autogenerate conserva las tres tablas mantenidas por Henry.

Las imágenes Python, PostgreSQL/pgvector y nginx están fijadas por digest. La
API corre como usuario sin privilegios. Los puertos publicados escuchan en
loopback. Esto prepara desarrollo local; el despliegue institucional no forma
parte de la aceptación de S1.

En cloud con proxy, el Dockerfile admite el certificado del entorno como secreto
de build. No desactivar TLS. La configuración guardada de Codex incluye el
comando de compilación con el proxy existente. Docker `vfs` necesita espacio
adicional para cada contenedor; no iniciar simultáneamente los contenedores
de migración y API y no eliminar volúmenes para liberar caché.

## Ingerir la muestra sintética

Estas órdenes cargan deliberadamente datos de pruebas identificados; no son
fuentes institucionales ni un fallback de producción:

```bash
chmod -R a+rX tecnologia/rag/tests/fixtures
docker compose --env-file tecnologia/infra/.env -f tecnologia/infra/compose.yaml exec api \
  /app/.venv/bin/willakuy-importar /fixtures/plazas-sinteticas.csv
docker compose --env-file tecnologia/infra/.env -f tecnologia/infra/compose.yaml exec api \
  /app/.venv/bin/willakuy-rag ingerir /fixtures/convocatoria-sintetica.pdf \
  --documento-id doc-demo-001 --titulo 'Convocatoria sintética de prueba' \
  --fuente-url https://example.org/fixtures/convocatoria-sintetica.pdf
```

El CSV devuelve salida 1: acepta cuatro filas y rechaza una fila sin fuente.
Repetirlo conserva cuatro registros. La ingesta PDF no duplica su hash. La
muestra usa fechas de 2030 y enlaces `example.org`; no demuestra vigencia ni
disponibilidad de una convocatoria oficial. La aceptación fija su reloj solo
en el servidor de pruebas; la API normal conserva America/Lima y el reloj real.

## Construir e iniciar Flutter

```bash
cd tecnologia/app
flutter pub get --enforce-lockfile
flutter analyze --no-pub
flutter test --no-pub --reporter expanded
flutter build web --no-pub --release --no-web-resources-cdn --dart-define=API_BASE_URL=http://127.0.0.1:8000
chmod -R a+rX build/web
cd ../..
docker compose --env-file tecnologia/infra/.env -f tecnologia/infra/compose.yaml up -d --wait web
```

Configurar `CLIENT_ORIGIN` y `API_BASE_URL` con los orígenes usados en el equipo.
Cambiar la URL de la API requiere recompilar Flutter. La UI muestra fragmentos,
título, página y fuente; no produce respuestas generadas en este sprint.

## Pruebas reproducibles y aceptación

### Disponibilidad documental S2

La salud SQL no acredita que E5 esté preparado. En modo real el runner espera
`GET /api/v1/documentos/disponibilidad` antes de la primera búsqueda desde Flutter
y después del reinicio, sin ejecutar una búsqueda de calentamiento. Solo acepta
200 con `{"estado":"disponible"}`; reintenta conexión/timeout/503 dentro del límite
operativo y falla ante proceso terminado, respuesta incompatible o límite agotado.
No cambia el timeout de 15 s del cliente ni el healthcheck SQL de Compose.

El límite predeterminado es 120 s, configurable mediante `--documental-timeout`:

```bash
uv run --no-sync python -m tecnologia.infra.acceptance --documental-timeout 120 --output .artifacts/acceptance
```

`disponibilidad-inicial.json` y `disponibilidad-reinicio.json` guardan PID,
límite, intentos, resultado y espera observada, también si la espera falla. No
son una medición interna exacta de carga del modelo ni un SLO. El modo
`--without-model` conserva su identificación como comprobación parcial y no
exige disponibilidad de un modelo deliberadamente ausente.

La espera inicial llegó con el PR #18. La aceptación final de S2 extiende el
recorrido con doble envío, manifiesto ausente/alterado, continuidad SQL y caída
documental de la DB temporal con recuperación sin recargar E5. Registra
`proceso-<PID>.json` para separar preparación y latencia de primera búsqueda y
comprobar una carga por proceso. La pausa de 750 ms solo permite observar el
doble envío; no se aplica a la primera búsqueda medida. Resultado y límites
en [ejecución S2](ejecucion-s2.md).

Usar un PostgreSQL local de pruebas donde se permita crear bases, nunca una DB
institucional. El runner crea nombres aleatorios terminados en `_test` y elimina
solo esas bases al terminar. No trunca ni elimina datos de otro entorno.

```bash
export WILLAKUY_TEST_ADMIN_URL='postgresql+psycopg://USUARIO:CLAVE_LOCAL@127.0.0.1:PUERTO/postgres'
export RAG_MODEL_MANIFEST=/ruta/absoluta/al/modelo/willakuy-model.json
export RAG_TEST_MODEL_MANIFEST="$RAG_MODEL_MANIFEST"
uv run --no-sync python -m tecnologia.infra.test_python
uv run --no-sync playwright install chromium
uv run --no-sync python -m tecnologia.infra.acceptance --output .artifacts/acceptance
```

El servidor de aceptación ocupa temporalmente 8000 y 8080; detener antes los
servicios que utilicen esos puertos. En cloud puede usarse Chromium instalado
con `CHROMIUM_EXECUTABLE_PATH=/usr/bin/chromium`. La aceptación comprueba HTTP,
Flutter, ingesta, evaluador real cargado/vacío, error de DB y reintento tras caída
de API. Escribe JSON, reportes de Elio, captura y logs fuera de archivos publicados.

Para trabajar sin pesos existen `test_python --without-model` y
`acceptance --without-model`. Son comprobaciones **parciales** y no cierran RAG
ni el sprint. La falta de modelo en el modo completo falla explícitamente.
El workflow `.github/workflows/sprint-01.yml` exige el modo completo y publica
evidencia de la ejecución; la validación de su YAML no acredita una CI remota.

Para detener el entorno sin borrar datos:

```bash
docker compose --env-file tecnologia/infra/.env -f tecnologia/infra/compose.yaml down
```

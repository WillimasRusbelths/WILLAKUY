# Ejecución del Sprint 7

## I1 · Entorno aislado del piloto interno

Responsable: Jhonatan Conde Taquiri.

El ensayo reutiliza `tecnologia/infra/compose.yaml` con
[`tecnologia/infra/.env.s7.example`](../../tecnologia/infra/.env.s7.example).
El proyecto `willakuy-s7-piloto` usa una red y un volumen PostgreSQL propios.

| Servicio | Dirección local por defecto | Variable |
| --- | --- | --- |
| PostgreSQL | `127.0.0.1:55437` | `DB_PORT` |
| API | `http://127.0.0.1:18000` | `API_PORT` |
| Flutter Web | `http://127.0.0.1:18080` | `WEB_PORT` |

### Preparar la configuración local

Desde la raíz del clon, con Docker Desktop iniciado y Flutter en el `PATH`,
copiar el ejemplo fuera del repositorio. Usar una contraseña local para el
ensayo y conservarla mientras se reutilice el mismo volumen. `RAG_MODEL_DIR`
debe ser la ruta absoluta del directorio que contiene el manifiesto verificado
`willakuy-model.json`. Compose monta ese directorio en solo lectura y mantiene
E5 en modo offline. La preparación del modelo se describe en
[Arranque integrado](arranque-s1.md).

```powershell
$envS7 = Join-Path $env:LOCALAPPDATA 'Willakuy\s7-piloto.env'
New-Item -ItemType Directory -Path (Split-Path -Parent $envS7) -Force | Out-Null
if (-not (Test-Path -LiteralPath $envS7)) {
    Copy-Item -LiteralPath 'tecnologia/infra/.env.s7.example' -Destination $envS7
}
$composeS7 = @('-p', 'willakuy-s7-piloto', '--env-file', $envS7, '-f', 'tecnologia/infra/compose.yaml')
```

Editar el archivo local para definir `POSTGRES_PASSWORD` y `RAG_MODEL_DIR`.
Si se cambia `WEB_PORT`, actualizar `CLIENT_ORIGIN` al origen exacto de Flutter.
Si se cambia `API_PORT`, compilar Flutter con el nuevo `API_BASE_URL`.

### Arrancar y comprobar

Ejecutar en orden y continuar cuando cada comando termine correctamente.

```powershell
docker compose @composeS7 config --quiet
docker compose @composeS7 build migrate
docker compose @composeS7 up -d --wait db
docker compose @composeS7 run --rm migrate
docker compose @composeS7 up -d --wait --wait-timeout 180 api

Push-Location 'tecnologia/app'
flutter pub get --enforce-lockfile
flutter build web --no-pub --release --no-web-resources-cdn --dart-define=API_BASE_URL=http://127.0.0.1:18000
Pop-Location

docker compose @composeS7 up -d --wait --wait-timeout 180 web
docker compose @composeS7 ps
(Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:18000/api/v1/salud').StatusCode
(Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:18080/').StatusCode
```

### Detener el piloto y comprobar el volumen

```powershell
docker compose @composeS7 down
docker compose @composeS7 ps --all --quiet
docker volume inspect --format '{{.Name}}' willakuy-s7-piloto_postgres_data
```

### Evidencia de la ejecución local

| Comprobación | Resultado observado |
| --- | --- |
| Base de código del ensayo | `73311a7` |
| Versiones | Docker Engine `28.0.4`, Compose `v2.34.0-desktop.1`, Flutter `3.35.7` |
| PostgreSQL, pgvector y Alembic | `16.12`, `0.8.1` y `0002_corpus_rag` |
| Proyecto, red y volumen | `willakuy-s7-piloto`, `willakuy-s7-piloto_default` y `willakuy-s7-piloto_postgres_data` |
| Puertos | `55437`, `18000` y `18080`, publicados en `127.0.0.1` |
| Arranque | `db`, `api` y `web` en estado `healthy`. Salud SQL y página web: HTTP 200. |
| Parada | 0 contenedores del piloto. El volumen PostgreSQL se conservó. |

La aceptación de plazas, búsqueda documental y recuperación tras un fallo
controlado de E5 corresponde a I2.

## I2 · Aceptación integrada

El [runner de S7][runner] aplica la [matriz EL1][matriz] usando el perfil de I1.
Desde un clon limpio, con Docker Compose, Flutter 3.35.7, Python 3.12 y uv
disponibles, preparar las dependencias y el modelo fijado del ensayo.

```sh
uv sync --locked --all-packages --group acceptance
uv run --no-sync playwright install chromium
uv run --no-sync willakuy-rag descargar-modelo --destino /ruta/absoluta/e5-s7
uv run --no-sync python -m tecnologia.infra.acceptance_piloto \
  --modelo /ruta/absoluta/e5-s7 --output .artifacts/s7/integracion
```

Usar un directorio de salida nuevo. El runner crea un proyecto Compose con
sufijo único y una contraseña efímera. Utiliza los puertos locales del ejemplo
salvo que se configuren `DB_PORT`, `API_PORT`, `WEB_PORT` y `CLIENT_ORIGIN` en el
entorno. El origen del navegador debe coincidir con el puerto web.

El runner verifica tres fases en la misma base aislada con fixtures sintéticas.
Con E5 válido, verifica la API y las dos fuentes desde Flutter. Recrea solo
la API con un manifiesto temporal inválido, vuelve a verificar la plaza y
comprueba los HTTP 503 documentales. Luego restaura E5 y contrasta nuevamente
los resultados de API. Al terminar detiene el proyecto y conserva su volumen.
El directorio de salida contiene sus resultados, versiones y capturas.

[runner]: ../../tecnologia/infra/acceptance_piloto.py
[matriz]: ../01-analisis-de-sistema/07-piloto-interno.md

### Resultado de I2

El [ensayo en GitHub Actions][ci-s7] aprobó el candidato `30c97c1` en el
checkout `2500b3e`, desde un clon limpio y con las fixtures de EL1. El
[reporte I2][reporte-i2] registra los tres estados de E5, las versiones,
la vigencia de la plaza y la procedencia documental. El proyecto aislado
finalizó con cero contenedores y conservó su volumen.

| Fase | Salud SQL | Disponibilidad documental | Búsqueda documental | Detalle y listado de plaza |
| --- | --- | --- | --- | --- |
| Manifiesto E5 válido | 200 | 200 | 200 | 200 |
| Manifiesto E5 inválido | 200 | 503 | 503 | 200 |
| Manifiesto E5 restaurado | 200 | 200 | 200 | 200 |

[Captura de la plaza][plaza-s7] · [Captura de hemeroteca v2][hemeroteca-s7] ·
[Artefacto de Actions][artefacto-s7] · [Contraste técnico de EL2][elio-s7]

[ci-s7]: https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/44956783906
[reporte-i2]: evidencia-s7-cierre/aceptacion-i2.json
[plaza-s7]: evidencia-s7-cierre/plaza-piloto.png
[hemeroteca-s7]: evidencia-s7-cierre/S5-03.png
[artefacto-s7]: https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/44956783906/artifacts/14728142290
[elio-s7]: ../01-analisis-de-sistema/07-piloto-interno.md#contraste-técnico-de-el2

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

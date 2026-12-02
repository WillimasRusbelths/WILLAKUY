# Carga del corpus PN12 para el ensayo en Render

La imagen del backend en el commit `008a51ff7af51cb245844d22d8d1164dec813ca3`
aplica migraciones, pero no carga las fixtures. Este procedimiento carga los
cuatro PDF sintéticos y el OCR de Henry revisado en el PR #87.

## Preparación

Trabajar desde un clon privado del repositorio en la rama
`feat/henry-carga-corpus-pn12`. El script necesita los PDF y el JSON de OCR
del repositorio, por lo que se ejecuta desde el clon con acceso a la base
de Render. Las fechas del catálogo son las fechas sintéticas usadas en la
prueba del PR #87.

```sh
git fetch origin feat/henry-carga-corpus-pn12
git switch --detach origin/feat/henry-carga-corpus-pn12
uv sync --locked --all-packages
```

El operador configura `DATABASE_URL` en su entorno privado con una URL
PostgreSQL con acceso a la base del servicio y confirma el valor efectivo
de `RAG_CORPUS` de la API. Si la URL de Render es interna, ejecutar desde
una máquina que pueda alcanzarla. La base debe tener la migración
`0006_avisos_publicacion`.

## Ejecutar y verificar

```sh
uv run --no-sync python -m tecnologia.infra.cargar_pn12 --corpus "$RAG_CORPUS"
```

El comando verifica los hashes de los PDF, las URL públicas, la revisión
de Alembic y la secuencia de las siete páginas. Incorpora el OCR, aprueba
las páginas revisadas, activa cada versión, crea las cuatro fichas y vincula
el cronograma con la fe de erratas. Se usan las URL públicas
`https://willakuy-web.onrender.com/fixtures/piloto-nube-12/` para las citas.
Los códigos de fecha son sintéticos.

La carga se confirma por documento. Si se interrumpe, repetir el mismo comando
reutiliza las versiones coincidentes y completa la carga. Si detecta una
ficha, versión activa o extracción incompatibles, se detiene para que el
operador contraste el estado. Las operaciones de publicación y vinculación
pueden generar eventos de aviso para los seguimientos existentes.

Verificar desde el origen público de la API, con `API_ORIGEN` configurado
por el operador:

```sh
curl -fsS "$API_ORIGEN/api/v1/publicaciones"
curl -fsSG "$API_ORIGEN/api/v1/documentos/buscar" --data-urlencode "q=DEMO-2027-014"
curl -fsSG "$API_ORIGEN/api/v1/documentos/buscar" --data-urlencode "q=DEMO-2027-002"
curl -fsS "$API_ORIGEN/api/v1/publicaciones/pn12-cronograma"
```

El catálogo debe incluir las cuatro fichas. Las consultas deben recuperar
la resolución y la fe de erratas respectivamente, con su hash, página y
URL pública. El cronograma debe mostrar la errata entre sus relacionadas.
Las páginas se cargan a partir del OCR local y la revisión visual registrada
en el PR #87. La aceptación con Mistral y Groq se verifica por separado.

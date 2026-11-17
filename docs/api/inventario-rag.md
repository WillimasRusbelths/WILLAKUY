# Inventario de ingesta documental v1

El inventario es un archivo JSON UTF-8 con `version: 1` y un arreglo no vacío
`documentos`. Las rutas relativas se resuelven desde el directorio del
inventario. El CLI lee los PDF del disco y conserva la URL como procedencia.

| Campo por fila | Valor |
| --- | --- |
| `archivo` | Ruta local del PDF con texto extraíble. |
| `documento_id` | ID estable de hasta 200 caracteres. Las revisiones conservan el ID. |
| `titulo` | Título del documento. |
| `fuente_url` | URL HTTP(S) sin credenciales. |
| `sha256` | SHA-256 en minúsculas de los bytes exactos del PDF local. |
| `tipo` | `sintetico` o `institucional`. |
| `autorizacion` | Referencia verificable para el operador, obligatoria si el tipo es `institucional`. |

El CLI comprueba la presencia de la referencia. El operador verifica el permiso
antes de incorporar el PDF institucional. Mantener pendiente cualquier muestra
sin autorización y usar el lote sintético para la aceptación.

El par `documento_id` y `sha256` identifica una versión y aparece una sola vez
por inventario. Ordenar las versiones de un mismo documento de anterior a
vigente. El PDF exacto que valida el CLI se utiliza para indexar. Una fila
inválida rechaza todo el inventario antes de acceder al almacenamiento.

## Uso

Desde la raíz del repositorio, usando PostgreSQL de pruebas y el modelo E5
verificado para el segundo comando.

```text
uv run willakuy-rag validar-inventario tecnologia/rag/tests/fixtures/corpus-s5/inventario-completo.json
uv run willakuy-rag ingerir-inventario tecnologia/rag/tests/fixtures/corpus-s5/inventario-completo.json
```

Configurar `DATABASE_URL`, `RAG_MODEL_MANIFEST` y `RAG_CORPUS` en el entorno
de pruebas. La validación solo requiere archivos locales y devuelve ID, hash y
cantidad de páginas por PDF. La ingesta devuelve un objeto JSON con
`procesados` y `pendientes`. Cada fila procesada indica `indexado` o
`existente`. Si el servicio falla durante la ingesta, se conserva el progreso y
se puede repetir el inventario completo con el mismo corpus y configuración.
El proceso sale con `0` si termina, `2` ante entrada inválida o conflicto de
metadatos, y `3` ante indisponibilidad del modelo o almacenamiento.

Para repetir la aceptación por fases, preparar una base de prueba nueva y
migrada. Cargar `inventario-auxiliar.json` en `s5-auxiliar` y
`inventario-base.json` en `s5-principal`. Comprobar el horario original antes
de cargar `inventario-revision.json` en `s5-principal`. El inventario completo
deja activa la versión revisada al terminar. La
[guía de evaluación](../01-analisis-de-sistema/05-corpus-documental.md#reproducir-el-contraste)
automatiza la secuencia y conserva el registro de cada ingesta.

[Inventario de ejemplo](../../tecnologia/rag/tests/fixtures/corpus-s5/inventario-completo.json) ·
[Casos de recuperación](../01-analisis-de-sistema/05-corpus-documental.md)

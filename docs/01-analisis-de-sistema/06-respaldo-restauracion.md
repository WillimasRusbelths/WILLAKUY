# Sprint 6 · Casos de respaldo y restauración

## EL1 · Datos del ensayo

Cargar la [fixture de plazas](../../tecnologia/rag/tests/fixtures/plazas-sinteticas.csv)
y fijar el reloj de plazas al 15 de enero de 2030, hora de Lima. En la misma
base de origen cargar el [inventario base](../../tecnologia/rag/tests/fixtures/corpus-s5/inventario-base.json)
y luego la [revisión](../../tecnologia/rag/tests/fixtures/corpus-s5/inventario-revision.json)
en `s5-principal`. Cargar el [inventario auxiliar](../../tecnologia/rag/tests/fixtures/corpus-s5/inventario-auxiliar.json)
en `s5-auxiliar`. Realizar el respaldo una vez cargados los tres inventarios.
Usar el mismo manifiesto E5 verificado y el mismo corpus al comparar origen
y destino. El detalle y la búsqueda del destino se consultan con los datos
del respaldo.

### Plaza para API y Flutter

Consultar `GET /api/v1/plazas/demo-001`. La respuesta esperada es HTTP 200.

| Campo | Valor esperado |
| --- | --- |
| ID y código | `demo-001`, `DEMO-001` |
| Institución, UGEL y cargo | Institución SINTÉTICA de prueba, `UGEL-DEMO-A`, Cargo SINTÉTICO de demostración |
| Publicación, cierre y estado | `2030-01-15`, `2030-02-01`, `VIGENTE` |
| Fuente | `https://example.org/fixtures/plazas.csv` |

Comparar los campos completos antes y después. Desde Flutter, abrir el detalle
de `DEMO-001` y comprobar el destino del enlace de fuente.

### Evidencia documental

Reutilizar los [casos de S5](../../tecnologia/rag/tests/fixtures/corpus-s5/casos.json)
con límite 5. Los inventarios contienen el SHA-256 completo y la URL de cada
archivo. Las URL de `example.org` son referencias sintéticas de prueba.

| Caso | Corpus | Evidencia esperada | Exclusiones |
| --- | --- | --- | --- |
| S5-03 | `s5-principal` | `s5-hemeroteca`, v2, prefijo `1bfcc88f`, página 2. «los jueves a las tres de la tarde». Abrir la fuente de v2 en Flutter. | hemeroteca v1 y hemeroteca auxiliar |
| S5-04 | `s5-principal` | `s5-huerto`, prefijo `ca5373bd`, página 2. «una regadera pequeña y guantes de jardinería». | hemeroteca v1 y hemeroteca auxiliar |
| S5-05 | `s5-auxiliar` | `s5-hemeroteca-auxiliar`, prefijo `0a0638eb`, página 1. «los sábados al mediodía». | documentos del corpus principal |

### Restauración y casos de fallo

| Escenario | Paso | Resultado esperado |
| --- | --- | --- |
| Restauración válida | Restaurar el archivo verificado en una base nueva del entorno aislado. | Registrar SHA-256 del respaldo, revisión Alembic, versiones de PostgreSQL y pgvector, y tiempos. La comprobación de esquema, la salud HTTP y los casos de plaza y documentos aprueban. |
| Base incompatible | Comprobar una base de prueba con revisión Alembic distinta de la del checkout o con pgvector distinto del origen. | La comprobación de compatibilidad de J1 rechaza el destino antes de aceptar sus resultados HTTP. |
| Archivo inválido | Intentar restaurar un archivo de prueba inválido en un destino nuevo. | Registrar el rechazo. El origen conserva sus datos y el destino sigue sin datos de la restauración. |
| Destino ocupado | Intentar restaurar un respaldo válido en un destino de prueba con datos previos. | Registrar el rechazo. Los datos previos del destino y del origen se conservan. |

## EL2 · Contraste integrado

Registrar en la matriz final el commit de I2, los reportes y las capturas,
el resultado observado por caso y la decisión del equipo.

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

El 18 y 19 de noviembre de 2026 (hora de Lima) se contrastaron las entregas
con los casos de EL1. I2 reunió las verificaciones en el candidato de cierre.

| Evidencia | Estado del contraste |
| --- | --- |
| I1 · Respaldo y restauración | Contrastado el 19 de noviembre de 2026 (hora de Lima). El reporte aprobó los seis escenarios. Conservó la revisión `0002_corpus_rag` y pgvector `0.8.7` de origen a destino. Verificó el rechazo de un respaldo inválido, de un destino ocupado y del propio origen, además de la reversión transaccional. [PR #51](https://github.com/WillimasRusbelths/WILLAKUY/pull/51) · [Reporte I1](https://github.com/WillimasRusbelths/WILLAKUY/blob/49afb1726fabd785d2862c9c392c08aa6dda6157/docs/00-gestion/evidencia-s6-jhonatan/resultado-i1.json) |
| J2 · API y plaza restaurada | En un ensayo con `pg_dump` y `pg_restore` sobre dos bases temporales, salud y detalle respondieron HTTP 200 en origen y destino. Los nueve campos públicos de `DEMO-001`, incluida su URL, coincidieron con la fixture. Una revisión ajena de Alembic en el destino fue rechazada antes de consultar la API. [PR #49](https://github.com/WillimasRusbelths/WILLAKUY/pull/49) |
| H2 · Recuperación | Henry registró S5-03, S5-04 y S5-05 con el pasaje esperado en primera posición antes y después de restaurar y con las exclusiones previstas. [PR #48](https://github.com/WillimasRusbelths/WILLAKUY/pull/48) |
| W2 · Navegador | El ensayo de Williams abrió las fuentes de `DEMO-001` y de la hemeroteca v2 de S5-03 sobre un destino restaurado. [PR #47](https://github.com/WillimasRusbelths/WILLAKUY/pull/47) |
| I2 · Aceptación integrada | Aprobado. [Reporte de I2](../00-gestion/evidencia-s6-cierre/aceptacion-i2.json) · [Capturas en Actions](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/44576092972/artifacts/14556079526) |
| Decisión técnica | Aprobada por revisión técnica delegada a Codex. La revisión conjunta queda pendiente de registro. |

### Contraste de API, recuperación y Flutter sobre la misma restauración

El 19 de noviembre de 2026 se probaron I1 (`49afb17`), J2 (`8385138`) y H2
(`f138f0a`) con PostgreSQL `16.12`, pgvector `0.8.1` y E5
`614241f622f53c4eeff9890bdc4f31cfecc418b3`. El respaldo se generó en
0,312 s y se restauró en 0,375 s. Su SHA-256 fue
`48f83160e0453033091304e6ae75833b31b8bb3512c77c4cf30e81eb4ee747e6`.

- J2 obtuvo HTTP 200 en salud y detalle, con los nueve campos de `DEMO-001` idénticos.
- H2 aprobó S5-03, S5-04 y S5-05 con la misma procedencia y las exclusiones esperadas.
- I1 rechazó el respaldo inválido y el destino ocupado. La base de prueba
  vacía siguió vacía y el inventario de las otras dos bases se conservó.

En una segunda ejecución, los mismos escenarios aprobaron y se incorporó el
recorrido de Williams (`2461844`) con Flutter 3.35.7 y Chromium sobre el mismo
destino restaurado. J2 se ejecutó desde `937dfe8`. El navegador abrió
`https://example.org/fixtures/plazas.csv` para `DEMO-001` y
`https://example.org/fixtures/s5/hemeroteca-v2.pdf` para S5-03, página 2.
El respaldo se generó en 0,438 s y se restauró en 0,484 s. Su SHA-256 fue
`0da0070ba7078dc73197b344d70a7ffa16f1da183bf679fcd37aa22c013f332e`.
[Reporte del ensayo](../00-gestion/evidencia-s6-elio/contraste-restauracion.json) ·
[Captura de la plaza](../00-gestion/evidencia-s6-elio/plaza-restaurada.png) ·
[Captura del documento](../00-gestion/evidencia-s6-elio/S5-03.png)

### Decisión técnica de EL2

El 19 de noviembre de 2026 (hora de Lima), Codex contrastó los casos de EL1,
el ensayo previo de Elio y el resultado de I2 a solicitud de Williams. El
[candidato integrado](https://github.com/WillimasRusbelths/WILLAKUY/commit/eb0a49d50db5502cb6bffee961ae625ca3497563) aprobó en [GitHub Actions](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/44576092972).
El checkout de esa ejecución fue `564a833e92f0501b0e0bc8955344a4d7c138a3e9`.

- La restauración conservó el esquema, la revisión Alembic `0002_corpus_rag`
  y pgvector `0.8.1`. Se verificó el SHA-256 del respaldo y se
  registraron 0,145 s para el respaldo y 0,242 s para la restauración.
- API y navegador verificaron `DEMO-001`. Los tres casos documentales
  recuperaron el pasaje esperado en primera posición antes y después. Flutter
  abrió las dos fuentes previstas, incluida la hemeroteca v2 en página 2.
- Los ensayos rechazaron un archivo inválido, un destino ocupado y una
  revisión Alembic incompatible. Se comprobó el estado conservado.

Se aprueba el cierre técnico del Sprint 6. La revisión conjunta del equipo
y las decisiones sobre infraestructura y acceso para el piloto quedan
pendientes de registro. [Reporte de I2](../00-gestion/evidencia-s6-cierre/aceptacion-i2.json) · [Acta de cierre](../00-gestion/cierre-s6.md)

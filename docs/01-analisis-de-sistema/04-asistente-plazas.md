# Sprint 4 — evaluación del asistente de plazas

Elio conserva la responsabilidad de EL1 y EL2. Codex preparó los casos y el
contraste inicial del 14 de noviembre de 2026. Juan Josué asumió, por
delegación de Elio, la actualización del contraste técnico y del checklist
para la revisión conjunta.

## EL1 · Casos y origen de los datos

Los [11 casos versionados](../../tecnologia/backend/tests/fixtures/asistente_plazas/casos-s4.json) usan el
[CSV sintético](../../tecnologia/rag/tests/fixtures/plazas-sinteticas.csv), el
[contrato HTTP de J1](../api/asistente-plazas-interface.md) y la gramática del
[servicio de Henry](../00-gestion/entrega-henry-s4.md). Los runners fijan el día
de consulta en `2030-01-15` con el reloj de prueba de Lima. Se importan cuatro
filas válidas. `demo-001` y `demo-002` son públicas y vigentes,
`demo-vencida` es pública y vencida, `demo-privada` es privada y
`demo-invalida` se rechaza por falta de fuente.

## EL2 · Contraste técnico para revisión

| Caso | Resultado esperado | Evidencia observada |
|---|---|---|
| EL1-01 · Catálogo | Catálogo SQL con UGEL-DEMO-A y UGEL-DEMO-B. | I1: catalogos_200. La prueba HTTP con PostgreSQL contrasta el catálogo con GET /api/v1/catalogos; test_tres_operaciones_desde_python fija los valores. |
| EL1-02 · Plazas vigentes | Listado SQL con demo-001 y demo-002, total 2; quedan fuera demo-vencida, demo-privada y demo-invalida. | I1: listar_vigentes. test_tres_operaciones_desde_python verifica los dos IDs. I2: asistente_resultado_con_fuente verifica que se muestra demo-001 y el enlace. |
| EL1-03 · Filtro por UGEL | Total 1, solo demo-001, con origen SQL y fuente https://example.org/fixtures/plazas.csv. | I1: listar_por_ugel_coherente_con_rest. test_asistente_http_con_postgresql_real contrasta el cuerpo completo con GET; test_filtros_literales fija total 1. |
| EL1-04 · Resultado vacío | Origen SQL, total 0 y lista vacía. Flutter muestra el mensaje de resultado vacío. | I1: listar_vacio_conserva_total_0. I2: asistente_vacio. |
| EL1-05 · Detalle público | Operación detalle, origen SQL, ID demo-001, VIGENTE y fuente del CSV. | I1: detalle_publico verifica ID y origen. test_tres_operaciones_desde_python contrasta la fuente con la fila persistida. |
| EL1-06 · Privacidad | Mismo código y mensaje para ambos IDs; sin datos de la plaza; cada respuesta conserva su propio ID de solicitud. | I1: privada_indistinguible_de_inexistente. test_asistente_http_con_postgresql_real verifica código, mensaje e ID HTTP. |
| EL1-07 · Fuera de alcance | La respuesta devuelve la consulta y el estado, sin datos SQL. Flutter muestra el alcance del asistente. | I1: no_soportada_sin_datos. I2: asistente_fuera_de_alcance. |
| EL1-08 · Entrada inválida | La solicitud se rechaza antes de llamar al servicio. | I1: entrada_invalida_422. test_valida_antes_del_servicio verifica que no se llama al servicio. |
| EL1-09 · Herramienta deshabilitada | Con la herramienta deshabilitada no se devuelven datos. Salud y listado REST siguen disponibles. | I1: herramienta_deshabilitada_503 y rutas_existentes_conservadas. |
| EL1-10 · Caída de PostgreSQL y recuperación | Durante la caída aparece Reintentar y se conserva el borrador. Tras restaurar PostgreSQL hay un solo POST nuevo con la misma consulta y respuesta SQL. | I1: db_caida_503_y_recuperacion. I2: asistente_fallo_y_reintento_sin_duplicados. El reporte registró la secuencia 503 → 200. |
| EL1-11 · Tiempo de SQL agotado | Al superar el plazo configurado de PostgreSQL, la API devuelve el error controlado sin resultados parciales. | test_asistente_http_con_postgresql_real provoca el timeout en PostgreSQL real. I1 e I2 no cubren ese 504. |

En la ejecución inicial, I1 e I2 quedaron aptos con PostgreSQL 16.12 y Flutter 3.35.7. El checkout de
GitHub `a89d62cfadbab48ab3cd2792c8b9d11c34945a29` estaba limpio y tiene el mismo árbol que el
commit `1cdd1de80d8598ea71532d01766ced84cdad8395` del PR #39. La suite Python pasó 461 pruebas y 71 subcasos.
Flutter pasó 42 pruebas y compiló para web. Los contrastes de pruebas Python de
la tabla corresponden a la suite de esa ejecución. Los reportes de I1 e I2
registran el resultado de las aserciones del runner.

- [Ejecución completa](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/43586636077)
  y [reportes y capturas](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/43586636077/artifacts/14110882511).
- SHA-256 de `s4/aceptacion/resultado.json`
  `e2ac99ad4fb22b62f046c82f3d89181a10bd80633770668314a3221c68c5c630`.
- SHA-256 de `s4/recorrido/resultado.json`
  `19ba9e9c667f4b3e245331170f710c7b2f9c82ef5e1d86a70d65a66ab8a2eee9`.
- [Prueba HTTP con PostgreSQL](../../tecnologia/backend/tests/test_asistente_sql_postgres.py)
  y [pruebas de validación HTTP](../../tecnologia/backend/tests/test_asistente_plazas_http.py).

### Contraste del candidato reconciliado con main

El 17 de noviembre de 2026, la CI del [PR #39](https://github.com/WillimasRusbelths/WILLAKUY/pull/39)
evaluó el candidato `8858a8c` con `main` en `2bb0f64`. El checkout de GitHub
fue `a629f10`. Pasaron 800 pruebas Python, 71 subcasos, 80 pruebas Flutter, la
compilación web y los recorridos con PostgreSQL y E5 reales. I1 e I2 registraron
`apto: true` y confirmaron la limpieza de sus bases temporales.
[Ejecución de CI](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/44127701166) ·
[Reportes y capturas de I1 e I2](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/44127701166/artifacts/14349690227).

| Tareas | Entrega | Evidencia contrastada en el candidato |
| --- | --- | --- |
| H1 y H2 | [PR #34](https://github.com/WillimasRusbelths/WILLAKUY/pull/34) | Las pruebas del intérprete y del servicio verifican los patrones y filtros literales, una sola llamada por consulta admitida y ninguna fuera de alcance. |
| J1 | [PR #35](https://github.com/WillimasRusbelths/WILLAKUY/pull/35) | OpenSpec y las pruebas del contrato verifican modelos y ejemplos. Se conservan el POST documental y el del asistente de plazas. |
| J2 | [PR #36](https://github.com/WillimasRusbelths/WILLAKUY/pull/36) | Las pruebas HTTP con PostgreSQL verifican habilitación, privacidad, el 504 de SQL y la recuperación. La regresión conserva Plazas y Documentos. |
| W1 y W2 | [PR #33](https://github.com/WillimasRusbelths/WILLAKUY/pull/33) | Pruebas Flutter y compilación web. I2 verifica resultado con fuente, vacío, fuera de alcance y un solo reintento con el borrador conservado. |
| I1 | [PR #37](https://github.com/WillimasRusbelths/WILLAKUY/pull/37) | El runner carga datos sintéticos, ejecuta las aserciones HTTP contra PostgreSQL real y comprueba la eliminación de la base temporal. Reporte `s4/aceptacion/resultado.json`. |
| I2 | [PR #38](https://github.com/WillimasRusbelths/WILLAKUY/pull/38) | El navegador reproduce la secuencia 503 → 200 y verifica la regresión de Plazas y Documentos. Reporte `s4/recorrido/resultado.json`. |
| EL1 | [Matriz de 11 casos](#el1--casos-y-origen-de-los-datos) | Se conserva la trazabilidad de cada caso al CSV sintético, a los recorridos o a la prueba HTTP de PostgreSQL para el 504. |

La guía de aceptación conserva el estado histórico de la ejecución local del
13 de noviembre. Para revisar EL1 e I2 sobre el candidato actual, usar la matriz
y los reportes enlazados arriba.

## Acta de revisión conjunta

| Campo | Registro |
| --- | --- |
| Candidato en revisión | `f9ab3c8` del [PR #39](https://github.com/WillimasRusbelths/WILLAKUY/pull/39). Conserva el código de `8858a8c` y suma el contraste y checklist. La [CI de esta revisión](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/44132567366) también aprobó. |
| Dictamen de arquitectura y backend | Por delegación de Juan Josué, J1 y J2 se consideran técnicamente aptos para integrar. La evidencia confirma el contrato, el uso del pool SQL, el tratamiento de errores y la convivencia con la ruta documental. Véase el [aporte de J1 y J2](https://github.com/WillimasRusbelths/WILLAKUY/pull/39#issuecomment-6954636381). |
| Dictamen de evaluación | Por delegación comunicada por Juan Josué, el contraste de EL2 considera técnicamente aptos los escenarios de S4. Los once casos tienen trazabilidad a pruebas o recorridos. El 504 de SQL se verificó mediante HTTP con PostgreSQL real. |
| Fecha de registro del dictamen de evaluación | 17 de noviembre de 2026 (hora de Lima). |
| Recomendación de integración | Integrar el candidato cuando conste la decisión conjunta y se autorice la fusión. Mantener el asistente deshabilitado por defecto conforme al diseño de S4. |
| Fecha, participantes y decisión conjunta | Pendientes de que el equipo registre su acuerdo u observaciones. La [conversación del PR #39](https://github.com/WillimasRusbelths/WILLAKUY/pull/39) queda como espacio para revisar el candidato de forma asincrónica y dejar constancia de la decisión. |

EL2 queda abierto en el [checklist](../../openspec/changes/sprint-04-asistente-plazas-sql/tasks.md)
hasta registrar esa decisión.

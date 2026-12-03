# Matriz de aceptación del piloto interno · Sprint 7

EL1 preparada por Codex por encargo del usuario ante la indisponibilidad de
Elio. La revisión conjunta del equipo se registra en EL2 después de I2.

## Datos sintéticos y configuración

- Usar una base PostgreSQL/pgvector vacía en un proyecto Compose aislado. Aplicar
  Alembic hasta la revisión vigente. Usar los orígenes y puertos locales de
  [I1](../00-gestion/ejecucion-s7.md).
- Sembrar [plazas-sinteticas.csv][plazas] con el importador de J2. La plaza
  pública `demo-001` (`DEMO-001`) tiene como publicación el día del ensayo
  según America/Lima y como cierre siete días después. Queda vigente en el
  listado público. La fuente esperada es `https://example.org/fixtures/plazas.csv`.
- Cargar [auxiliar][auxiliar] en `s5-auxiliar`, luego [base][base] y
  [revisión][revision] en `s5-principal`. Buscar en `s5-principal` con los
  [casos S5-03 y S5-04][casos]. Conservar versión SHA-256, página y URL.
- Montar el manifiesto verificado de `intfloat/multilingual-e5-small`, revisión
  `614241f622f53c4eeff9890bdc4f31cfecc418b3`, en solo lectura y modo offline.

| Caso | Comprobación | Resultado esperado y evidencia |
| --- | --- | --- |
| S7-01 | Arranque y carga | Flutter servido en el origen de I1. Salud SQL y disponibilidad documental en HTTP 200. Alembic en `0002_corpus_rag`. Siembra inicial con cuatro plazas aceptadas y la fila sin fuente rechazada. Los tres inventarios deben quedar procesados y sin pendientes. Registrar versiones, commit, orígenes, migración, ingestas y perfil E5. |
| S7-02 | CORS en salud SQL y disponibilidad documental | El origen configurado recibe su valor exacto en `Access-Control-Allow-Origin`. Un origen ajeno carece de esa cabecera. Registrar ambos resultados en las tres fases. |
| S7-03 | Plaza pública desde API y Flutter | Detalle y listado vigente en HTTP 200 con `DEMO-001` y sus nueve campos públicos. Flutter muestra las fechas de la siembra y abre la URL de la fixture. Conservar el reporte y la captura `plaza-piloto.png`. |
| S7-04 | Procedencia y exclusiones | API HTTP 200. Entre los cinco primeros resultados, S5-03 recupera `s5-hemeroteca` v2, página 2, con «los jueves a las tres de la tarde» y la URL `https://example.org/fixtures/s5/hemeroteca-v2.pdf`. S5-04 recupera `s5-huerto`, página 2, con «una regadera pequeña y guantes de jardinería» y la URL `https://example.org/fixtures/s5/huerto.pdf`. En ambas respuestas se excluyen hemeroteca v1 y el documento auxiliar. Flutter abre la fuente de S5-03. Conservar las coincidencias con los hashes del inventario, las exclusiones y la captura `S5-03.png`. |
| S7-05 | Fallo controlado de E5 | Recrear solo la API con un manifiesto inválido en un directorio temporal. Salud SQL, detalle y listado de `DEMO-001` permanecen en HTTP 200. Disponibilidad y búsqueda documental responden HTTP 503 con `SERVICIO_NO_DISPONIBLE`. Registrar estados y diagnóstico del manifiesto. |
| S7-06 | Recuperación y parada | Restaurar el montaje válido y recrear la API. Disponibilidad y búsqueda devuelven HTTP 200. Repetir S7-02, el contraste de plaza por API y el contraste documental por API de S7-04. Detener la composición y registrar cero contenedores del piloto y la conservación del volumen aislado. |

Las URLs de ejemplo identifican fuentes sintéticas. La comprobación de
navegador verifica el destino del enlace con el recurso sintético del runner.

[plazas]: ../../tecnologia/rag/tests/fixtures/plazas-sinteticas.csv
[auxiliar]: ../../tecnologia/rag/tests/fixtures/corpus-s5/inventario-auxiliar.json
[base]: ../../tecnologia/rag/tests/fixtures/corpus-s5/inventario-base.json
[revision]: ../../tecnologia/rag/tests/fixtures/corpus-s5/inventario-revision.json
[casos]: ../../tecnologia/rag/tests/fixtures/corpus-s5/casos.json

## Contraste técnico de EL2

El ensayo I2 del 21 de noviembre de 2026, hora de Lima, dio `apto: true`.
Codex contrastó el [reporte I2][reporte] del checkout `2500b3e` con EL1
por encargo del usuario, ante la indisponibilidad de Elio.

| Caso | Resultado observado | Evidencia en I2 |
| --- | --- | --- |
| S7-01 | Flutter respondió HTTP 200. Alembic migró a `0002_corpus_rag`. Se aceptaron cuatro plazas y se rechazó la fila sin fuente. Se procesaron los tres inventarios sin pendientes. E5 quedó offline y en solo lectura, con la revisión esperada. | `web_http`, `versiones`, `siembra`, `ingestas`, `perfil_valido` |
| S7-02 | El origen web recibió su valor exacto en la cabecera CORS. La cabecera estuvo ausente para el origen ajeno en salud SQL y disponibilidad documental de las tres fases. | `salud_y_cors` en `inicial`, `fallo_e5` y `recuperacion` |
| S7-03 | El detalle y el listado de `DEMO-001` respondieron HTTP 200. La plaza estuvo vigente con publicación el 21 y cierre el 28 de noviembre. Flutter abrió la URL de la fixture. | `inicial.plaza`, `flutter.plaza` y [captura de la plaza][captura-plaza] |
| S7-04 | S5-03 y S5-04 devolvieron los pasajes esperados en primera posición, ambos en página 2, con los hashes y URLs del inventario. Los resultados excluyeron hemeroteca v1 y el documento auxiliar. Flutter abrió la fuente de hemeroteca v2. | `inicial.busqueda`, `flutter.documento` y [captura de hemeroteca][captura-documento] |
| S7-05 | El comprobador diagnosticó `manifiesto_invalido`. Salud SQL, detalle y listado de plazas siguieron en 200. Disponibilidad y búsqueda documental devolvieron 503 con `SERVICIO_NO_DISPONIBLE`. | `perfil_invalido` y `fallo_e5` |
| S7-06 | Con el manifiesto válido restaurado, búsqueda y disponibilidad volvieron a 200. Se repitieron las comprobaciones de plaza, CORS, procedencia y exclusiones. Compose terminó con cero contenedores del piloto y conservó el volumen PostgreSQL. | `recuperacion` y `parada` |

**Dictamen técnico.** Los seis casos cumplen EL1. El [PR de integración][pr]
queda listo para revisión conjunta. La decisión del equipo sigue pendiente de
registro y EL2 permanece abierta en OpenSpec.

Para el piloto institucional quedan pendientes los acuerdos con la DREA sobre
el entorno objetivo, las condiciones de despliegue y las muestras autorizadas.

[reporte]: ../00-gestion/evidencia-s7-cierre/aceptacion-i2.json
[captura-plaza]: ../00-gestion/evidencia-s7-cierre/plaza-piloto.png
[captura-documento]: ../00-gestion/evidencia-s7-cierre/S5-03.png
[pr]: https://github.com/WillimasRusbelths/WILLAKUY/pull/59

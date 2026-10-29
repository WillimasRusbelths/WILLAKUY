# Avance S2 — Juan Josué

Inicio: 2026-10-25; actualización: 2026-10-28, America/Lima. Base inicial: `75ca8a6`.
Rama de implementación: `feat/s2-j1-j3-arranque-documental`.
Cambio SDD: `sprint-02-estabilidad-consulta-documental`.
Estado: **J1–J3 y documentación J4 integradas en main mediante el PR #18**.
Juan confirmó la visualización autenticada de J4; el PR #19 publicó las leyendas
corregidas. La aceptación final y el cierre técnico delegado a Codex están en
[el acta S2](cierre-s2.md). Los resultados de las ejecuciones previas que siguen
conservan su fecha y alcance; no se presentan como nuevas aprobaciones humanas.

Publicación: [PR #18](https://github.com/WillimasRusbelths/WILLAKUY/pull/18),
fusionado el 2026-10-27 con autorización explícita de Juan en
`4bc26255a31dff08e9507eebb626b35af208314f`. Commits de implementación `0e8e63e`,
documentación `64a1202` y ajuste del runner `65d1a2d`. También con autorización
de Juan se fusionaron #15 en `6eef414` y #16 en `b7d72e7`; la rama de
implementación incorporó main mediante `5be6990`.
La combinación temporal aprobada se distingue de la CI remota del PR.

[Resumen verificable de entorno, fuentes y resultados](evidencia-s2-juan/integracion-20261027.json).

## CI aprobada e integración del PR #18

La [CI 40543592695](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/40543592695)
aprobó sobre el commit final del PR, `65d1a2dbf36ccd869c6ec71ce6a62efbcea217bb`:

- **279 pruebas Python y 45 subcasos aprobados**, con PostgreSQL 16/pgvector y E5 reales.
- **19 pruebas Flutter aprobadas**, análisis y build web correctos.
- Aceptación completa con navegador y servicios reales, en modo real, con reinicio/reintento.
- Imagen API construida, Compose validado, OpenSpec y Ruff aprobados.

Esta ejecución corresponde al commit del PR antes de la fusión; no se presenta
como una nueva CI del commit de merge ni como una ejecución realizada hoy.
La integración de contratos/backend con H1/H2 está publicada en `main`.
La evidencia local descrita más abajo conserva su base, entorno y resultados originales.
La CI de esta entrega no cierra W1/W2, EL2 ni I2/I3 del equipo, ni acredita revisión
conjunta semanal o aprobación institucional.

## Ajuste puntual del runner solicitado por Juan

Tras fusionar H1/H2, la CI [40540660163](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/40540660163)
aprobó 264 pruebas Python, 45 subcasos y 19 pruebas Flutter, pero falló al esperar
Página 2 en el navegador. El runner solo esperaba salud SQL antes de buscar y
después del reinicio. Juan solicitó realizar el ajuste siguiente; se incorpora
esa colaboración puntual sin atribuir autorización/revisión de Jhonathan ni
considerar terminadas sus tareas I2/I3.

El runner ahora espera únicamente `/api/v1/documentos/disponibilidad` en ambos
puntos. Reintenta conexión/timeout/503 con límite configurable de 120 s; falla
ante proceso terminado, estado inesperado, cuerpo incompatible o plazo agotado.
No hace búsquedas de calentamiento, no retrasa salud SQL ni amplía los 15 s de
Flutter. Guarda PID, límite, intentos, duración observada y resultado, también
cuando la espera falla. El modo parcial sin modelo no exige disponibilidad.

Tests controlados: **15 aprobados**, incluyendo rechazo de 200 fuera de plazo y
ausencia de mensajes privados en errores/evidencia. La guía operativa vigente
documenta `--documental-timeout`. No se cambian dependencias, workflow, Compose,
modelo, evaluador ni checklist compartido.

El runner completo corregido se ejecutó localmente con PostgreSQL 16.12/pgvector,
E5 verificado, API y Flutter reales: **aprobado en modo real**, sin
`--without-model`. Incluyó evaluación cargado/vacío, rechazo de PDF inválido,
regresión SQL, caída real/restauración de DB, primer recorrido con navegador,
caída de API, reinicio y reintento conservado. Las esperas fueron 14 886,51 ms
(PID 418) y 16 966,91 ms (PID 572), con límite de 120 s; no son latencia de búsqueda.
La ejecución registró base `3e71a75` y árbol modificado por este ajuste. Evidencia
local completa en `.artifacts/s2/aceptacion-runner-20261027/`; se conserva esa
distinción respecto de la CI aprobada del commit publicado `65d1a2d`.

## Contrato y coordinación J1

Juan confirmó en este chat que Henry, Williams y Jhonathan están de acuerdo con
los métodos `preparar/comprobar_disponibilidad/buscar` y la ruta
`GET /api/v1/documentos/disponibilidad` de D1/D3. Se registra su comunicación,
sin atribuir comentarios directos, firmas ni revisiones APPROVED en GitHub.

Se actualizan conjuntamente OpenAPI, contrato RAG, backend y tests de ejemplos:
seis rutas, nueva respuesta `Salud` y errores 422/503 existentes. Se conservan
schemas/argumentos de búsqueda y plazas, fuentes, CORS y configuración SQL interna.
Los contratos se integraron junto con J2/J3 en el PR #18, sobre H1/H2 reales ya
fusionados. La CI citada acredita esa integración funcional; la conformidad de
consumidores sigue registrada como comunicación de Juan, sin revisión formal atribuida.

## Construcción J2 y pruebas J3

- Una tarea por lifespan; fábrica/importaciones fuera del event loop. Estados
  `preparando`, `listo`, `fallido`, `cerrando`, sin proveedor parcial.
- GET de búsqueda/disponibilidad no prepara ni reintenta. Entrada inválida mantiene
  422 antes de obtener el proveedor. Fallos de disponibilidad devuelven 503 seguro.
- Comprobación pública de almacenamiento por llamada, sin acceso a internos RAG.
  DB recuperada conserva el proveedor; modelo fallido requiere corrección/reinicio.
- Cierre observa/espera preparación antes de liberar el Engine. No se afirma que
  cancelar un await pueda detener la carga de Torch en un hilo.
- Tests controlados propios de preparación lenta/fallida, fábrica fuera del event
  loop, validación durante preparación, vacío, recuperación, reutilización y cierre.
- El test previo de fábrica reintentada por búsqueda se sustituye explícitamente
  por fallo persistente y recuperación en nuevo lifespan; se conservan los tests
  de errores, resultados incompatibles, límite, citas y privacidad.
- Tres casos adicionales PostgreSQL: SQL HTTP/interno durante preparación lenta o
  fallida controlada; ciclo con motor real, corpus vacío, caída/recuperación de DB
  sin recarga, manifiesto ausente y recuperación por reinicio. No se omiten con skip.

Los proveedores controlados viven exclusivamente en tests. No se añaden métodos
ficticios al motor, fallback de producción ni búsquedas de calentamiento.
Henry publicó H1/H2 reales en los PR #15/#16 y se probaron juntos con el backend
mediante un snapshot temporal, sin worktree ni merge. Posteriormente ambos PR se
fusionaron con autorización explícita en main y la rama de implementación. Un proveedor S1
incompatible sigue respondiendo 503. La CI del backend aprobó antes de su integración.

## Integración local en snapshot del 2026-10-27 (histórico)

Dependencias exactas: H1 `d78ff9120aae39ae3c44c3679a607e98ebe21831`, H2
`752a70c7d83a4c916fb4b42b4f1d1af83b182752`. Se aplicaron sus deltas sobre la base
`75ca8a6` en `.artifacts/s2/integracion-20261027/`, incorporando las fuentes/tests
locales de Juan. No se modificaron el paquete RAG del checkout, las ramas ni PR
ajenos, el workflow, el runner de Jhonathan o el checklist de Elio.

Entorno aislado Docker: Python 3.12.15 y uv 0.12.23, dependencias del `uv.lock`
sin cambios; PostgreSQL **16.12** y pgvector **0.8.1**, imagen fijada por digest
en la guía. Red y contenedor propios `willakuy-juan-s2-20261027` y
`willakuy-juan-s2-db-20261027`, sin puertos públicos ni conexión a los servicios
Supabase de otro proyecto. El helper crea/elimina solo sus bases aleatorias propias.
E5 se descargó explícitamente mediante la CLI oficial del módulo y se verificó su
manifiesto/revisión/hashes antes de ejecutar en modo offline.

Comando dentro de la imagen temporal:

```bash
uv run --no-sync python -m tecnologia.infra.test_python
```

Resultado: **264 aprobadas, 45 subcasos aprobados, cero errores/fallos/omisiones**,
en 140,78 s; advertencia existente Starlette/httpx visible. El XML JUnit contabiliza
309 casos incluyendo los 45 subcasos. Se ejecutaron los dos escenarios SQL real
durante preparación controlada y el ciclo HTTP con motor real. Este último también
ingiere el PDF sintético en un proceso separado y verifica página 2, pasaje DEMO-A,
hash y URL en resultados HTTP, caída real de DB y recuperación sin otra preparación,
fallo por manifiesto ausente y recuperación en nuevo lifespan.

La herramienta SQL de ese escenario usa el Engine de la aplicación con
`pool_pre_ping`, como producción; el pool del fixture de persistencia es distinto.
No se añadió un reintento para esconder una conexión rota. Los proveedores
controlados no sustituyen el motor del escenario real.

Evidencia local en `.artifacts/s2/resultados-20261027/python.log` y `python.xml`;
dependencias/base en `.artifacts/s2/integracion-20261027.json`. Son artefactos
locales, no enlaces de CI ni una ejecución de los PR en GitHub.

### Regresión Flutter del 2026-10-27

El SDK global 3.41.4 fue rechazado por la restricción del proyecto; no se amplió
esa restricción. Se descargó Flutter **3.35.7 / Dart 3.9.2** del archivo oficial,
revisión `adc901062556672b4138e18a4dc62a4be8f4b3c2`, y se verificó el SHA-256 del ZIP
`b804653bfd2ad27f8d376c62a608ea2c7cbd49ff2b85010af6f8a53aa352fd62` contra el
catálogo HTTPS oficial antes de extraer. El SDK queda aislado en `.artifacts/s2/`,
sin actualizar la instalación global.

Una primera ejecución del análisis encontró el límite de rutas largas del SDK
en Windows. Se resolvió con una asignación temporal de unidad hacia ese mismo
directorio, sin modificar el SDK ni el producto. Después:

- `flutter pub get --enforce-lockfile`: aprobado, versiones conservadas.
- `flutter analyze --no-pub`: sin incidencias, 30,1 s.
- `flutter test --no-pub --reporter expanded`: **19 aprobadas**.
- `flutter build web --no-pub --release --no-web-resources-cdn
  --dart-define=API_BASE_URL=http://127.0.0.1:8000`: aprobado, 36,0 s.
- `uv.lock` y `pubspec.lock`: sin modificaciones.

Logs locales `flutter-pub.log`, `flutter-analyze.log`, `flutter-test.log` y
`flutter-build.log` en `.artifacts/s2/resultados-20261027/`. Esta regresión usa
el cliente integrado de la base; no acredita las tareas W1/W2 de Williams.

### Recorrido real con navegador del 2026-10-27

Comprobador local de J3, reutilizando `server`/`browser_checks` existentes sin
editar el runner compartido. Chromium de Playwright se instaló en una imagen
temporal propia. Se migró otra DB temporal y se ingirió el PDF en un proceso
separado antes de iniciar cada API sin modelo residente.

**Resultado aprobado**: dos procesos distintos, SQL 200 mientras disponibilidad
documental respondía 503; tras disponibilidad 200, la primera búsqueda de cada
proceso se envió desde Flutter, sin GET de búsqueda previo. La UI mostró página 2,
formulario DEMO-A y URL del PDF. Pasaron también plazas, detalle, fuente y filtro.

| Proceso | Arranque hasta disponibilidad | Espera tras salud SQL | Primera búsqueda Flutter |
|---|---:|---:|---:|
| PID 123 | 22 761,41 ms | 19 273,44 ms | 100,42 ms |
| PID 220, tras reinicio | 19 071,80 ms | 16 347,73 ms | 92,73 ms |

Los tiempos de disponibilidad son observaciones del comprobador, no medición
interna exacta de preparación ni un SLO. La latencia de búsqueda se mide desde
el evento de solicitud al de respuesta del navegador, separada del arranque;
ambas quedaron bajo los 15 s del cliente. No se incrementó ese timeout.

Otro proceso con manifiesto ausente conservó salud/plazas 200 y disponibilidad
503; entrada inválida respondió 422. Al corregir la configuración y reiniciar,
la disponibilidad volvió a 200. DB caída real y recuperación sin recarga se
comprobaron en la suite Python anterior.

JSON y capturas locales: `recorrido-juan.json`, `recorrido-juan-1.png` y
`recorrido-juan-2.png` bajo `.artifacts/s2/resultados-20261027/`. El primer intento
del comprobador local falló al resolver su import desde fuera del workspace,
antes de crear DB o iniciar escenarios; se corrigió la invocación, sin modificar
el producto. El resultado aprobado es la ejecución posterior completa.

Este recorrido local no da por terminada I3: no incorpora las tareas propias de
Williams ni acredita el entorno o la entrega de Jhonathan. Comprueba la combinación
local de backend/motor y la regresión del cliente de la base. La integración
posterior publicada en `main` se acredita por separado al inicio de este documento.

## Arquitectura J4

[Vista integrada](../02-arquitectura-software/arquitectura-integrada.md) con C4 de
contexto/contenedores, SVG en `docs/img/` y fuentes `.drawio` en
`docs/img/editables/`. Misma geometría/nombres base; el ciclo documental backend/RAG
está integrado y el sprint completo continúa abierto. No representan generación
LLM, un RAG remoto ni despliegue institucional implementado. Se preservan
históricos S1 y cambios archivados.

## Verificación inicial del 2026-10-25 (histórico)

- `.venv/Scripts/python.exe -m pytest tecnologia/backend/tests -m 'not postgres' -q`:
  **117 aprobadas**. Selección parcial explícita: no acredita PostgreSQL/E5 real.
  Tras añadir los tres escenarios PostgreSQL, la colección registra 117 seleccionadas
  y **28 deseleccionadas**. Advertencia existente de Starlette/httpx visible.
- Ruff: código y formato del backend aprobados, 23 archivos.
- OpenSpec 1.14.1: `validate --all --strict --no-interactive`, seis elementos
  aprobados (cinco specs y el cambio S2). No es evidencia funcional.
- Docker instalado, pero `docker info` no conecta con
  `dockerDesktopLinuxEngine`: el motor local no está iniciado. No se arrancan,
  reinician ni modifican servicios/volúmenes ajenos. No se presenta aceptación
  PostgreSQL local aprobada ni se sustituye por otra versión de PostgreSQL.
- Pruebas PostgreSQL/E5 nuevas, Flutter y aceptación fría integrada: pendientes.
  No se atribuye a esta rama la CI histórica verde de S1/SQL ni la aceptación I3.
- Revisión local de diagramas: render con Edge oculto, XML y enlaces relativos.
  Comprobación de visualización/descarga en GitHub pendiente de publicación.

Comando para reproducir la aceptación de Python, con H1/H2 integrados, manifiesto
verificado y PostgreSQL 16/pgvector real disponible:

```bash
uv run --no-sync python -m tecnologia.infra.test_python
```

El runner exige `WILLAKUY_TEST_ADMIN_URL` y `RAG_TEST_MODEL_MANIFEST`; crea y
elimina solo sus bases temporales propias. No usar `--without-model` como cierre.
La aceptación completa de I3 se coordina con Jhonathan. La colaboración puntual
en su runner solicitada por Juan se describe arriba; no equivale a cerrar I3.

## Resultado actualizado para el seguimiento de Elio

| Tarea | Avance y pendiente antes de cierre |
|---|---|
| J1 | Acuerdo comunicado y contrato con ejemplos comprobados; integrado en main por PR #18. |
| J2 | Backend integrado con H1/H2 reales por PR #18; CI aprobada, incluida aceptación con navegador. |
| J3 | Regresión integrada aprobada: CI final de 279 pruebas Python y 45 subcasos, más 19 Flutter; snapshot local previo de 264 pruebas conservado por separado. |
| J4 | Arquitectura y parejas imagen/editable integradas; Juan confirmó el 2026-10-28 que ambos diagramas y sus editables funcionan en GitHub. Corrección local de leyendas pendiente de publicación. |

Se comprobó por el conector GitHub el contenido de los dos SVG y sus dos `.drawio`
publicados en `64a1202`. El navegador sin sesión recibió 404; ese intento no
acreditó visualización remota. Posteriormente, el 2026-10-28, Juan respondió
«Sí, ambos diagramas y editables funcionan» tras solicitarle comprobar la vista
de arquitectura en `main` desde su sesión de GitHub. Se registra como comprobación
comunicada por Juan, sin atribuir al agente una inspección del navegador autenticado.

Comprobación adicional del 2026-10-28: el conector autenticado recuperó los cuatro
archivos del commit integrado `4bc2625`. Se corrigió localmente la leyenda
«S2: preparación/disponibilidad en construcción» a «S2: ciclo documental integrado
en main» en ambos SVG y sus editables. XML y correspondencia de textos entre
imagen/fuente comprobados; ambos renders locales de Edge inspeccionados, sin
recortes ni texto superpuesto. Capturas en `.artifacts/s2/revision-j4-20261028/`.
La corrección aún no está publicada y el acceso por API no acredita el render
dentro de GitHub. La confirmación de Juan corresponde a la versión publicada,
anterior a esta corrección local; al publicarla debe comprobarse de nuevo su render.

No se modifica el checklist compartido: Elio coordina su actualización contrastando
esta evidencia y los PR. No se declaran completas las tareas con criterios aún
pendientes ni se crea un sprint individual. La integración autorizada del PR #18
está realizada y la comprobación visual de J4 fue confirmada por Juan. Quedan
publicar la actualización documental y de leyendas, comprobar ese render actualizado,
el contraste coordinado de evidencia/checklist por Elio, la revisión conjunta semanal y el
cierre/archivo SDD cuando el equipo complete los criterios del sprint.

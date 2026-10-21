# S1-01.4: integración real y revisión del cliente

> Registro histórico anterior a la integración. Los bloqueos descritos se resolvieron
> en S1; ver `docs/00-gestion/cierre-s1.md` y `docs/00-gestion/evidencia-s1/`.

Inspección técnica realizada el 14 de octubre de 2026 UTC (13 de octubre en Lima).
Es una revisión del código disponible, no una firma de Elio, Henry ni Williams.

## Estado verificable del repositorio

| Componente | Rama y commit revisados | Hallazgo |
|---|---|---|
| Base y Elio | `main`, `test/s1-evaluacion-rag`: `60932b47dcd34070528b2f980fd52e89306d7667` antes de esta entrega | Contratos, fixtures y mock; sin motor |
| Henry | `feat/s1-rag-pdf`: `60932b47dcd34070528b2f980fd52e89306d7667` | Mismo árbol de base; `src/` contiene únicamente `.gitkeep`, no paquete instalable ni DB/modelo |
| Jonathan | `chore/s1-entorno-ci`: `60932b47dcd34070528b2f980fd52e89306d7667` | No hay Compose de DB del producto en esta base |
| Williams | `feat/s1-flutter-consulta`: `5ecd7f973d47175d08336e873d3a16c4429baa3e` | Implementación y tests del cliente disponibles |
| Juan | `feat/s1-api-plazas`: `ae228e9510a008c2ff8f96b1f67f44aaeb13c6b4` | Rama adelantada; no se atribuye prueba integrada de su backend a esta revisión |

Comprobación local: `importlib.util.find_spec('willakuy_rag')` devuelve `None`.
No hay proveedor real que ejecutar en esta entrega. No se crea un reemplazo del
motor de Henry ni se calcula una supuesta tasa real a partir de los dobles.

## Revisión estática del recorrido de Williams

Archivos revisados en el commit anterior; rutas relativas a `tecnologia/app/`.
La guía `docs/00-gestion/entrega-williams-s1.md` informa 19 pruebas, análisis y build
ejecutados por su autor. Aquí **no se reejecutaron Flutter ni esos 19 tests**:
el ejecutable Flutter no está disponible en este entorno. Tampoco se reprodujo
un navegador conectado a servicios reales. Los puntos siguientes son hallazgos
estáticos y un guion de aceptación que debe ejecutarse al integrar.

| Recorrido | Evidencia inspeccionada | Resultado de la revisión |
|---|---|---|
| Listado → filtro UGEL | `lib/presentation/plazas_page.dart`: `_load`, `onChanged`, `_ugel`, `_pagina` | Cambiar filtro reinicia página a 1 y solicita datos; conserva filtro para reintentar |
| Plaza → detalle | `PlazaDetailPage`, `HttpConsultaRepository.detalle` | Solicita el ID seleccionado; rechaza un ID distinto; presenta código, estado, fechas y fuente |
| Consulta → evidencia | `lib/presentation/documentos_page.dart` | Muestra título, página, `SelectableText(fragmento.texto)` y `SourceLink`; etiqueta “Fragmentos recuperados” |
| Fuente | `lib/presentation/widgets/source_link.dart` | Botón abre URL externa; URL copiable y mensaje si falla; falta comprobar apertura con fuente real |
| Error y reintento | `lib/presentation/widgets/async_result.dart` y `_ultimaConsulta` | Distingue carga/error/vacío y permite reintentar la consulta efectivamente enviada |
| Validación | `lib/data/http_consulta_repository.dart` | Comprueba consulta, límite, hash con formato SHA-256, página >=1, URL HTTP(S) y score finito |
| Cobertura declarada | `test/consulta_widgets_test.dart`, `test/http_consulta_repository_test.dart` | Existen tests de filtro/detalle, vacío, error/reintento y citas; su existencia no equivale a ejecución aquí |

### Incidencias y límites comprobables

1. **Bloqueo de aceptación: motor y DB RAG ausentes.** Sin 4.3/4.4 no puede
   realizarse la prueba de página real ni demostrar que los embeddings recuperan
   evidencia. Se mantiene 1.4 pendiente.
2. **Trazabilidad visible mejorable, no incumplimiento del mínimo S1.** El modelo
   `Fragmento` y el adaptador conservan `documentoId` y `version`, pero la tarjeta
   documental muestra título/página/texto/fuente, no ID/hash. Para auditar versiones
   desde la UI conviene añadir un detalle copiable con ID y versión; Williams
   decide e implementa esa mejora en su rama. No se modifica su código aquí.
3. **Validación de citas en el cliente es de formato.** Un SHA-256 bien formado
   de otra versión o una página positiva equivocada pasan esa validación. No es
   un fallo del contrato de presentación; por eso este evaluador contrasta las
   citas con el PDF real y la aceptación no debe descansar solo en el cliente.
4. **Datos de ejemplo no acreditan fuentes reales.** Los enlaces `example.org`
   del mock no demuestran acceso a documentos institucionales; comprobar ese
   recorrido al usar un corpus autorizado. No inferir institucionalidad o vigencia.

## Guion de aceptación integrado preparado

Precondiciones: paquete público real y migraciones de Henry/Juan; DB/pgvector de
Jonathan; modelo/revisión registrados; PDF sintético identificado ingerido;
cliente de Williams compilado contra API real. Usar entorno aislado de pruebas.

| Paso | Acción | Evidencia requerida | Estado |
|---|---|---|---|
| 1 | Ejecutar CLI real con los 18 casos y metadata de corpus/modelo | JSON/MD, commit, comando, hash y registro de ingesta real | Bloqueado por Henry/DB |
| 2 | Repetir CLI contra corpus de pruebas vacío | 18 consultas `[]`, sin excepción ni fallback | Bloqueado por Henry/DB |
| 3 | Buscar formulario DEMO-A desde Flutter | Fragmento de p. 2, título y fuente del PDF ingerido; comparar JSON con UI | Pendiente de integración |
| 4 | Consultar apertura y luego requisitos | Resultados de p. 1 y p. 2 según pregunta, sin respuesta fija del mock | Pendiente de integración |
| 5 | Consultar salario no presente | Registrar distractores; la UI los muestra como evidencia recuperada, no como salario inventado | Pendiente de integración |
| 6 | Recuperar texto adversarial de p. 3 | Texto literal sin ejecución; observar efectos del motor con la prueba de Henry | Pendiente de 4.4 |
| 7 | Filtrar UGEL, abrir detalle y fuente | ID coincide con API y registro importado; estado y URL verificables | Pendiente de servicios reales |
| 8 | Detener/restaurar API o servicio de pruebas | Error, reintento y conservación de consulta/filtro; ningún dato ficticio | Pendiente de servicios reales |
| 9 | Henry revisa casos, métricas, incidencias y resultados | Revisión humana registrada en PR; repetir pruebas tras correcciones | Pendiente |

Los IDs de casos son locales, no tickets Jira. No se archiva el cambio OpenSpec,
no se cierra el sprint y no se declara aceptación institucional ni RAG generativo.

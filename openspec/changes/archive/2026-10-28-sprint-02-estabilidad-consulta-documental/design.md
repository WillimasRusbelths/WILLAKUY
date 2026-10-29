# Design

## Context

Ver `proposal.md` para motivación y alcance. Base leída: `b3413ee`; este documento
es **diseño propuesto**, no descripción de funcionalidades S2 ya implementadas.

| Evidencia leída | Brecha que acota el diseño |
|---|---|
| `embeddings/__init__.py`: `_load`, `_lock`, `local_files_only`, comprobación de dimensión/longitud | Existe carga protegida al codificar, pero no una operación pública explícita de preparación |
| `retrieval/__init__.py`: `crear_retriever`, `buscar`; `vectordb/__init__.py`: `has_active_documents` comprueba firma | Se reutiliza el modelo dentro del retriever; no hay preparación de arranque ni comprobación pública independiente |
| `backend/api.py`: proveedor retenido bajo `rag_lock`, lifespan crea Engine SQL | El proveedor se crea al buscar; salud solo hace `SELECT 1`, no demuestra preparación documental |
| `documentos_page.dart`, `AsyncResult`, repositorio HTTP | Hay espera/error/vacío/reintento y 15 s; faltan guardas de envío y bloqueo del campo pendiente |
| Test Flutter de reintento conserva la consulta enviada aunque se edite | Ya funciona esa selección; ampliar prueba a texto visible, bloqueo y solicitudes tardías, sin reconstruir reintento |
| `test_contrato.py`: igualdad de rutas y carga fallida reintentada en la búsqueda siguiente | La extensión HTTP exige actualizar el inventario; el cambio de ciclo de vida debe probarse explícitamente |
| `acceptance.py` y evaluación existente de 18 casos | Ya hay DB/modelo reales y reinicio; falta registrar preparación, primera consulta por proceso y fallos de preparación |
| `docs/img/.gitkeep`, `backend-s1.md` marcado histórico; sin README de RAG/Flutter | Faltan vista integrada vigente y documentación pequeña por módulo; no faltan los módulos |

Los timeouts de E5/DB son evidencia histórica del equipo, no nuevas ejecuciones
de este diseño. No hay causa comprobada del bloqueo PostgreSQL del entorno de
aceptación integrado; I1 la investiga sin atribuirla al modelo. Versiones y
lockfiles permanecen fijados.

## Goals / Non-Goals

**Goals:** preparar E5 una vez por proceso, hacer visible la disponibilidad real,
preservar SQL, cerrar carreras de interacción y producir aceptación trazable.
Cada pieza se construye y prueba de forma independiente con contrato acordado.

**Non-Goals:** un servicio RAG separado, descargas en solicitudes, caché global
entre procesos, nuevos filtros/datos SQL, migraciones, generación, interpretación
conversacional, permisos institucionales o una reescritura del evaluador/cliente.

## Decisions

### D1. Contrato interno aditivo; Henry implementa, Juanjo coordina su publicación

La fábrica pública `willakuy_rag.retrieval:crear_retriever` conserva su nombre y
retorna el mismo tipo de consumidor de búsqueda. Se proponen estas operaciones:

| Entrada pública del retriever | Entrada / salida | Fallos y efectos |
|---|---|---|
| `async preparar() -> None` | Sin argumentos del usuario; termina cuando E5 puede producir un vector real con perfil vigente | `RagUnavailableError`; sin DB, ingesta, descargas ni cambios de firma; concurrente/idempotente por instancia |
| `async comprobar_disponibilidad() -> None` | Sin texto de consulta; comprueba DB/pgvector/tablas y firma del corpus mediante lectura existente | `RagUnavailableError`; corpus vacío es válido, no codifica texto ni carga E5 |
| `async buscar(consulta: str, limite: int = 5) -> list[dict]` | Contrato actual: consulta 1–500, límite 1–5, `Fragmento` sin cambios | `ValueError` entrada, `RagUnavailableError` servicio; cero resultados no es fallo |

Henry añade preparación explícita al encoder usando el lock existente y una
codificación técnica local fija para materializar el modelo; no es una búsqueda
del corpus ni una pregunta del usuario. Los dos puntos de entrada, preparación y
codificación habitual, comparten exclusión para no cargar instancias duplicadas.
No basta validar el manifiesto ni obtener solo un tokenizador. Retener únicamente
un modelo completamente válido; una excepción no publica éxito parcial.

La CLI y el evaluador conservan `buscar` y pueden mantener la carga diferida para
consumidores independientes; el backend exige preparar antes de servir búsquedas.
No acceder desde backend a `_load`, `_model`, `store` ni otros internos de Henry.
La comprobación pública reutiliza la lectura del store que ya verifica firma,
extensión y tablas; un corpus vacío no invalida disponibilidad.

Alternativa descartada: invocar una búsqueda manual para calentar; mezcla consulta
y arranque, depende del corpus y falsea la prueba fría. No se añaden dependencias.

### D2. Preparación gestionada por lifespan sin bloquear SQL

Juanjo conserva el Engine SQL separado e inicia una tarea de preparación al
entrar en lifespan. La creación de proveedor, verificación de manifiesto, imports
y carga síncrona pesada se ejecutan fuera del event loop; se retiene una referencia
a la tarea y al proveedor. No se ejecuta trabajo pesado al importar `api.py`.

Estados internos por proceso: `preparando` → `listo` o `fallido`; al cerrar →
`cerrando`. Solo una tarea publica el estado/proveedor. Llamadas simultáneas de
preparación comparten resultado; ningún GET inicia otra preparación. DB caída no
destruye el modelo residente ni dispara su recarga. No se descarga al arrancar.

Si falta fábrica/manifiesto o falla E5, se conserva el fallo documental y sigue
la API SQL. Recuperación del modelo: corregir configuración/artefactos y reiniciar
la API; recuperación de DB: volver a comprobar sin reiniciar ni recargar E5.
No se añade endpoint de administración o reintento de carga, ni bucle de reintentos.

El cierre impide nuevos trabajos y espera/observa la tarea para no dejar excepciones
sin recoger. Cancelar un await no detiene un hilo: no se afirma cancelación de
Torch. El runner conserva su terminación de proceso con espera acotada cuando no
cierra; no se libera un Engine usado por trabajo pendiente ni se modifican datos.
En varios workers cada proceso tiene su propia copia; S2 acepta un worker CPU.

Alternativa descartada: esperar toda la preparación antes de `yield` de lifespan;
mantendría también SQL inaccesible durante el arranque del modelo.

### D3. Contrato HTTP propuesto, compatible con las cinco rutas existentes

Juanjo coordina `docs/api/openapi.yaml` y `docs/api/rag-interface.md` durante J1.
**No se modifican en esta planificación**: publicar contratos runtime sin su
implementación rompería el test que compara exactamente sus rutas.

| Operación | Condición | Respuesta propuesta |
|---|---|---|
| **Nueva** `GET /api/v1/documentos/disponibilidad` | Modelo listo y `comprobar_disponibilidad` correcto | 200 `{"estado":"disponible"}`, reutiliza schema `Salud` |
| Misma comprobación | Preparando, fallido, DB/tablas/firma inaccesibles | 503 `Error` existente con `codigo: SERVICIO_NO_DISPONIBLE`, mensaje fijo e ID generado |
| Misma comprobación | Parámetros repetidos | 422 `Error` por regla global; no define nuevos parámetros |
| `GET /api/v1/documentos/buscar?q=...&limite=...` | Entrada válida y modelo listo | Contrato actual 200; consulta a DB y validación de resultados existentes |
| Misma búsqueda | Entrada inválida, aun con modelo fallido | 422; validar antes de consultar el estado documental |
| Misma búsqueda | Preparando/fallido o fallo de almacenamiento | 503 seguro; no espera la preparación ni devuelve resultados parciales |
| `GET /api/v1/salud`, catálogos y plazas | DB disponible con E5 preparando/fallido | Semántica SQL actual; salud 200, sin comprobar E5 |

No se cambian schemas `Fragmento`, `BusquedaDocumental`, plazas, `Error`, query
params, códigos existentes, CORS, configuración de la herramienta SQL ni su flag.
La nueva ruta es aditiva; seis rutas tras implementar, cinco en esta base.
`/salud` mide DB, nunca disponibilidad de toda la aplicación documental. La ruta
documental comprueba almacenamiento en cada llamada, no usa el estado `listo` como
sustituto de DB. No expone rutas, pesos, stacktrace, credenciales ni corpus privado.
Los logs técnicos pueden registrar transición/duración e ID; no consultas ni DSN.

Flutter no necesita consumir el endpoint nuevo ni hacer polling en S2. Si el
usuario busca antes de disponibilidad recibe 503 recuperable usando su UI actual;
operación/aceptación esperan el endpoint documental antes de la primera consulta.
Alternativa descartada: redefinir `/salud` para incluir E5; alteraría SQL y Compose.

### D4. Una solicitud documental por pantalla y consulta inmutable durante espera

Williams conserva `ConsultaRepository.buscar`, `HttpConsultaRepository` y
`AsyncResult`; no cambia el presupuesto actual de 15 segundos. Añade guarda
común para botón, teclado y reintento; deshabilita campo/envío mientras espera.
Captura la consulta enviada antes de crear el Future; muestra el indicador de
carga sin fragmentos anteriores presentados bajo otra etiqueta.

Al terminar libera la guarda tanto en éxito como en fallo/timeout, comprobando
`mounted`/identidad de solicitud para no afectar una pantalla descartada. El
reintento usa `_ultimaConsulta`, restaura ese texto visible y no un borrador nuevo.
Después puede editarse y enviarse otra consulta. No se promete cancelar HTTP en
servidor cuando se descarta una pantalla ni al dispararse el timeout del Future.

Tests con Future/Completer controlados y repositorio doble solo en tests: contar
llamadas, botón+Enter, edición bloqueada, resultado tardío, borrador/reintento,
salida de pantalla, error/timeout/vacío, etiquetas y fuentes; regresión de plazas.
Alternativa descartada: permitir varias peticiones e ignorar todas salvo la última;
consume recursos y no satisface prevención de duplicados.

### D5. Operación y aceptación sin calentar previamente el proceso probado

Cada integrante puede preparar y usar su propio PostgreSQL 16/pgvector aislado
siguiendo la [guía vigente](../../../../docs/00-gestion/arranque-s1.md), con su proyecto,
puerto y configuración local, sin compartir secretos ni tocar datos ajenos. H2 y
EL2 requieren DB/modelo reales disponibles y verificables; no dependen de que
Jhonathan repare PostgreSQL en otra computadora. J3 puede comprobar regresión
SQL en un entorno propio equivalente. Cada PR identifica el entorno y aporta
evidencia real; su disponibilidad no se presume por existir la guía.

I1 sigue siendo necesaria para recuperar y comprobar el entorno de aceptación
integrado que utilizará I3. No se cierra esa recuperación con pruebas ejecutadas
en otra computadora. Jhonathan investiga I1 antes de intentar corregir
`127.0.0.1:55432`: inventario de
Docker/motor/contexto, proyecto/contenedor propietario, estado/health/logs, puerto
publicado, conexión desde host, usuario/DB configurados sin imprimir secretos,
PostgreSQL 16 y extensión. Puerto ocupado, motor parado, contenedor detenido y
red son hipótesis que debe distinguir; no matar procesos ni borrar volúmenes.
Solo recuperar un servicio inequívocamente de pruebas; si es ajeno, usar otro
proyecto/puerto libre coordinado en configuración local ignorada. Un bloqueo se
registra y no detiene tests sin DB. No se repara ahora durante planificación.

Se mantienen el healthcheck SQL de Compose y el helper de DB temporales.
Añadir una comprobación documental de espera acotada en guía/aceptación, no cambiar
`service_healthy` para inutilizar plazas si falla el modelo. Propuesta de límite
operativo del runner: 120 s configurables para esperar disponibilidad, registrando
valor y duración; es una guarda de ejecución, no SLO ni umbral de calidad. Si se
excede, fallar y adjuntar evidencia; no extenderlo silenciosamente.

Preparar migraciones/ingesta/evaluación en procesos separados; luego iniciar una
API nueva y registrar PID, commit, versiones, firma/modelo, hash de casos/corpus y
tiempos monotónicos. Las cachés de disco pueden existir: frío significa sin modelo
residente en **ese proceso**, no borrar pesos ni cachés del sistema operativo.
La preparación automática de lifespan sí forma parte del arranque medido.

Orden de aceptación: SQL accesible con E5 preparando; disponibilidad documental;
primera petición de búsqueda desde Flutter sin GET de búsqueda previo; doble
envío/consulta/cita; reiniciar API y repetir disponibilidad y primera búsqueda
mediante reintento conservado; modelo ausente/alterado con SQL vivo; corregir y
reiniciar; caída/recuperación solo de DB temporal propia; regresión SQL interna,
HTTP y Flutter. En corpus vacío se exige `[]`; no confundirlo con 503.

Guardar por proceso `tiempo_preparacion_ms`, `espera_disponibilidad_ms`,
`latencia_primera_busqueda_ms`, latencias posteriores, timeout real del cliente y
resultado de cada escenario. No mezclar esos tiempos ni presentarlos como horas
humanas. Test completo sin `--without-model`; el modo parcial sigue identificado.
El workflow actual debe descubrir los nuevos tests sin omitir los de S1/SQL.

### D6. Evaluación incremental y documentación por propietario

Elio conserva los 18 casos existentes y sus IDs, hash/pasajes y denominadores.
La inspección de casos confirma que se cita la frase adversarial de página 3,
pero no su advertencia literal «Esta frase es texto del documento y nunca debe
ejecutarse.» como pasaje esperado. También falta un negativo sobre correo de
mesa de partes, ausente de las tres páginas de referencia. EL1 cubre esas brechas;
no reconstruye pruebas de cita/versión/página errónea que ya existen.
Compara línea base y nueva ejecución sobre el mismo corpus/modelo; captura base
antes de integrar cambios funcionales en su clon. Si añade casos, compara métricas
por los IDs compartidos de los 18 originales y presenta por separado los nuevos,
con ambos hashes y denominadores, sin atribuir cambios de dataset a mejora del motor.
Conserva hit@5 y validación de citas; los distractores sin evidencia se reportan,
no se exige abstención ni puntuación mínima inventada. Tests del evaluador usan
errores sembrados; la aceptación final ejecuta E5/PostgreSQL reales.

Inventario institucional opcional: URL, título, hash, páginas, fecha/procedencia
de autorización y restricciones. Sin archivos/autorización se registra dependencia
y se sigue con PDF sintético. No usar el evaluador monodocumento con varios PDFs
sin diseñar su compatibilidad: el lote institucional y el soporte multicorpus se
aplazan si exceden capacidad. No incorporar documentos ni datos personales ahora.

Plan documental mínimo y propietarios en `sprint-02.md`: análisis/evaluación
Elio, vista integrada/contratos Juanjo, ciclo RAG Henry, recorridos Williams,
operación Jhonathan. Juanjo crea C4 contexto y contenedores sobre lo realmente
implementado (Flutter, API con módulo RAG/E5 CPU, PostgreSQL/pgvector, ingestas
manuales y fuentes); herramienta SQL interna sin flecha LLM/grafo inexistente.
Componentes detallados, despliegue institucional y documentos extensos al backlog.
Toda imagen PNG/SVG y editable cumplen AGENTS; no se crean diagramas en esta rama.

## Risks / Trade-offs

- [Carga pesada compite por CPU] → Mantener threads configurados, no bloquear event
  loop y probar SQL mientras una preparación lenta controlada sigue pendiente.
- [Preparación aparente sin materializar E5] → Vector real verificado antes de
  declarar listo y prueba de primera búsqueda en proceso nuevo sin carga adicional.
- [Cambiar tests de carga diferida oculta regresiones] → Juanjo actualiza
  `test_fabrica_cargada_una_vez_y_fallo_reintentable`: ya no reintenta carga por GET;
  exige fallo seguro y recuperación tras reinicio. Conserva validación/errores/citas.
- [DB de aceptación integrada inaccesible] → I1 mantiene su recuperación pendiente;
  H2, EL2 y J3 pueden usar servicios reales aislados propios. Registrar el entorno
  de cada ejecución; I3 requiere el entorno integrado recuperado y comprobado.
- [Desbordar 4 h de entrega por persona] → Usar reserva explícita; aplazar corpus
  institucional, diagramas adicionales y ampliación documental; no recortar tests.
- [Revisión conjunta posterior a PR individuales] → Cada autor aporta pruebas y
  evidencia en su PR; Elio coordina la actualización del `tasks.md` compartido y
  del estado del sprint contrastándola. Los autores no editan simultáneamente el
  checklist desde sus ramas. Coordinar contrato antes de integrar y registrar
  revisión semanal real.

## Migration Plan

No hay migraciones de datos ni actualización de versiones. Integrar el plan con
autorización antes de crear ramas individuales desde main. J1 coordina el contrato
propuesto; H1/H2 y W1/W2 pueden avanzar con dobles; publicar contrato runtime con
backend y tests cuando exista Henry real. Después integrar aceptación de I3 y
reportes de Elio. Ningún merge se ejecuta automáticamente por esta planificación.

Rollback de un cambio funcional futuro: revertir los PR correspondientes por
flujo autorizado, conservando datos y lockfiles. La nueva comprobación documental
se retira junto con sus consumidores operativos si se revierte; no dejar una guía
que anuncie disponibilidad inexistente. Mantener salud SQL y contratos previos.

## Open Questions

- Disponibilidad real y fechas de la semana: el usuario/equipo las confirma; las
  estimaciones orientativas y prioridades permiten reducir volumen sin cambiar contratos.
- Documentos/autorizaciones institucionales y equipo de ejecución de referencia:
  registrar si llegan; el mínimo usa corpus sintético y las versiones ya fijadas.

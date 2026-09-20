# WILLAKUY — Base de alcance, arquitectura y trabajo SDD

Fecha: 20 de septiembre de 2026. Horizonte: 13 semanas restantes.
Estado: propuesta técnica revisada para empezar la construcción; las decisiones institucionales pendientes no se presentan como aprobadas por DREA.

## 1. Evidencia revisada y conclusión

Se revisó el contenido de `Plan_Tecnico_MVP1_WILLAKUY.docx`, fechado el 16 de septiembre de 2026. Ese plan limita el MVP a oportunidades de trabajo y prácticas, utiliza Flutter, FastAPI y PostgreSQL, y añade LangGraph, LangSmith, pgvector, Firebase y Evolution API. Excluye resoluciones, OCR y RAG documental. El registro manual/importación constituye su fuente de alimentación. La discusión posterior sobre subir PDF y hacer OCR no demuestra que ese cambio se haya incorporado al plan.

El contexto de trabajo aportado indica la rama `feat/bootstrap-willakuy` y OpenSpec inicializado para Codex. No se ha inspeccionado el repositorio del equipo ni la computadora del usuario; el agente de VS Code debe comprobar el estado real antes de escribir archivos.

Juicio técnico: el núcleo es viable como piloto acotado en 13 semanas. No es prudente comprometer todas las integraciones originales. La disponibilidad de datos y de un operador pesa tanto como la programación. Codex ayuda a implementar, pero no reemplaza validación con DREA, revisión de código, pruebas ni operación posterior.

## 2. Producto propuesto

WILLAKUY será una plataforma de consulta de convocatorias y oportunidades de trabajo y prácticas publicadas por las instituciones incluidas en un piloto delimitado. Permitirá registrar información verificada, buscar con filtros, revisar el detalle y acceder a la fuente oficial. Incorporará consulta en lenguaje natural sobre esos registros después de estabilizar el buscador.

Alcance institucional inicial propuesto: DREA y, como máximo, una UGEL que acepte participar. No se asume que una UGEL alimentará el sistema ni que existe una API institucional. La lista de instituciones será configurable. La cobertura real aparecerá en la interfaz y en el informe; no se prometerá cobertura regional completa.

Se mantienen los tipos TRABAJO y PRACTICA, pero no se inventarán publicaciones de prácticas si la fuente piloto no las ofrece. La aplicación podrá mostrar un estado vacío adecuado.

## 3. Cambios respecto del plan anterior

| Tema | Decisión para estas 13 semanas | Motivo |
|---|---|---|
| Dominio | Convocatorias, trabajo y prácticas del piloto | Evita volver al acervo general de resoluciones |
| Canal principal | Flutter web adaptable a celular y escritorio | Una superficie prioritaria de pruebas |
| Android | Entregable condicionado; APK después de validar la web | Compartir código no elimina pruebas específicas |
| IA | Consulta acotada que extrae filtros y consulta registros | Mantiene valor inteligente sin RAG documental |
| WhatsApp/Evolution | Fuera del compromiso de estas 13 semanas | Introduce otra integración y operación de sesiones |
| OCR y carga de PDF | Fuera del núcleo; enlazar publicación/PDF oficial | Un OCR no convierte tablas variables en registros confiables |
| Administración | Panel mínimo dentro de la misma app Flutter | Evita construir dos paneles; login, listado y formulario bastan |
| CSV/Excel | CSV condicionado a volumen; Excel directo se pospone | La carga manual debe funcionar primero |
| Firebase | Solo autenticación administrativa | No duplicar datos en Firestore ni activar FCM/Storage sin necesidad |
| pgvector | Ampliación condicionada a evaluación | Los filtros y búsqueda textual resuelven el núcleo |
| LangGraph/LangSmith | Pospuestos; adaptador LLM y métricas locales | El flujo inicial no necesita un grafo de agentes |
| Caché sin conexión | Pospuesta | No presentar oportunidades vencidas como vigentes |
| Infraestructura | Un despliegue de piloto, monolito modular | Sin microservicios, Kubernetes, Redis ni workers inicialmente |

Estos recortes son recomendaciones nuevas. Si Android o WhatsApp son obligaciones formales de la universidad o DREA, se debe intercambiar alcance antes de comprometerlos: por ejemplo, posponer IA/CSV/semántica para dar espacio al canal exigido. No añadirlos encima del mismo calendario.

Flutter se conserva por coherencia con el plan. Su soporte web está documentado oficialmente: https://docs.flutter.dev/platform-integration/web. Si el repositorio ya tiene otro frontend funcional o nadie conoce Flutter, evaluar el costo concreto de continuar antes de migrar o reconstruir.

## 4. Alcance funcional

### Obligatorio

1. Consulta pública sin cuenta.
2. Listado paginado de oportunidades y búsqueda por texto.
3. Filtros combinables: institución convocante, tipo, ubicación y especialidad/área. Modalidad cuando conste en la fuente.
4. Detalle con convocatoria, puesto, requisitos resumidos, vacantes si se conocen, fechas, estado, fuente y fecha de última verificación.
5. Identidad administrativa y autorización comprobada en backend desde la primera función de escritura.
6. Registro manual de convocatoria y sus oportunidades; edición, publicación, cierre, suspensión, cancelación y retiro.
7. Validaciones de publicación, trazabilidad y control de duplicados.
8. Estados de interfaz: carga, vacío, error, reintento y ficha vencida/cancelada.
9. Despliegue reproducible, respaldo/restauración, pruebas de funciones críticas y manuales breves.

### Objetivo de IA dentro del plan, con puerta de calidad

Una consulta como “¿hay prácticas de Sistemas en Huamanga?” se traduce a filtros validados. La respuesta se construye con tarjetas obtenidas por el backend. No interpreta requisitos completos del PDF ni determina si una persona es apta. Ante falta de resultados dice “No encontramos oportunidades registradas que coincidan”, sin afirmar que no existen en toda la región.

La entrega inteligente requiere proveedor, presupuesto y evaluación. Si no supera el umbral, se entrega el buscador validado y se declara explícitamente el módulo IA como experimental o pendiente; no se presenta una simulación como IA funcionando.

### Ampliaciones condicionadas

Importador CSV con previsualización, APK Android y búsqueda semántica. Como máximo se selecciona una ampliación en la semana restante 9 si existe capacidad medida. Ninguna debe consumir las semanas de piloto y entrega.

### Fuera de alcance

Resoluciones, OCR, RAG documental, scraping, carga automática desde todas las UGEL, sincronización con base/API DREA, WhatsApp, alertas, favoritos, cuentas ciudadanas, postulación, CV, adjudicación, pagos, iOS, tienda de aplicaciones, modo offline y alta disponibilidad. No se promete integración institucional ni hosting permanente sin acuerdo.

## 5. Fuente de información y operación

Flujo: publicación oficial → operador revisa → registra borrador y puestos → valida campos contra fuente → publica → revisa ampliaciones/cancelaciones → actualiza y deja auditoría.

El sistema sabe que hay una convocatoria porque un operador la registra. La IA no descubre convocatorias nuevas. Las fechas permiten calcular vencimiento, pero no detectar que una fuente externa cambió.

Durante el piloto puede operar un integrante autorizado. Antes de la entrega debe existir responsable institucional o quedar documentado que se entrega únicamente un piloto académico sin mantenimiento institucional acordado.

Propuesta de rutina: comprobar las fuentes del piloto cada día hábil y antes de publicar una modificación; ajustar frecuencia con DREA. Es una carga operativa que debe tener responsable y tiempo, no una capacidad automática del software. Si consume horas del equipo, se descuenta del desarrollo.

Registrar URL de publicación y, cuando exista, URL directa del documento. Para el MVP el backend no descarga URLs arbitrarias. El operador verifica el enlace; así se evita introducir un importador remoto dentro de un simple formulario.

Muestra propuesta: 20–30 publicaciones oficiales representativas para analizar estructura y reglas, incluyendo vencimientos, ampliaciones, anulaciones y convocatorias con varios puestos. Meta de piloto: hasta 50 convocatorias si existen y se pueden verificar. Registrar cantidades reales; los datos sintéticos se identifican y se limitan a pruebas, nunca se publican como reales.

Pendientes para resolver en semana restante 1:

| Decisión | Responsable propuesto | Evidencia |
|---|---|---|
| Instituciones, tipos y usuarios del piloto | Williams con DREA | Acta o registro de coordinación |
| Fuentes y responsable de actualización | Williams y Juanjo con oficina responsable | Lista de fuentes y rutina acordada |
| Ejemplos y semántica de fechas | Juanjo y Jhonathan | Muestra con campos contrastados |
| Hosting, presupuesto y custodio | Henry con Williams | Ficha de alternativas y pendientes |
| Obligaciones Android/WhatsApp/IA | Williams con tutor | Alcance académico confirmado |

La base local, contratos y pruebas se pueden construir mientras se resuelven estos pendientes. No hace falta esperar acceso a una base de datos DREA.

## 6. Arquitectura

Arquitectura propuesta: monolito modular con capas sencillas y adaptadores para dependencias externas. Un backend y una base de datos. Separar dominios no significa desplegar microservicios.

```mermaid
flowchart TD
    U[Consulta pública] --> F[Flutter web]
    O[Operador] --> F
    F --> A[API FastAPI]
    F --> I[Firebase Auth]
    A --> I
    A --> P[PostgreSQL]
    A --> L[Proveedor LLM opcional]
    P --> B[Respaldo externo]
```

| Componente | Elección | Responsabilidad |
|---|---|---|
| Cliente | Flutter/Dart, Riverpod, go_router, Dio | Pantallas públicas y panel mínimo |
| API | Python, FastAPI, Pydantic | Contratos REST y validación |
| Persistencia | PostgreSQL, SQLAlchemy, Alembic | Datos, consultas y migraciones |
| Identidad | Firebase Auth + verificación en API | Identificar operador; rol local en PostgreSQL |
| IA | Adaptador de proveedor con salida estructurada | Extraer intención y filtros permitidos |
| Calidad | pytest, pruebas Flutter, GitHub Actions | Reglas de negocio e integración |
| Despliegue | Docker Compose, proxy Caddy o equivalente ya existente | API, PostgreSQL, web estática y HTTPS |

Fijar versiones compatibles al inspeccionar el repositorio y conservar archivos de bloqueo. No actualizar herramientas globales ni migrar versiones existentes solo por preferencia. Node se necesita para la herramienta OpenSpec; no implica un segundo backend Node.

Módulos de negocio: instituciones, convocatorias, oportunidades, administración, búsqueda y auditoría. El módulo IA se agrega después.

Capas: routers/esquemas → servicios → repositorios → PostgreSQL. Los servicios concentran publicación, vigencia y filtros. Los routers no contienen SQL; las pantallas no contienen reglas de autorización. No crear interfaces genéricas, buses o capas vacías para operaciones simples. Los adaptadores están justificados para identidad y proveedor LLM.

Organización sugerida, adaptable a lo existente:

| Ruta | Uso |
|---|---|
| `apps/api/app/api/` | Routers, esquemas y dependencias |
| `apps/api/app/services/` | Reglas y casos de uso |
| `apps/api/app/repositories/` | Consultas y persistencia |
| `apps/api/app/db/` | Modelos, sesión; migraciones junto a la API |
| `apps/api/app/integrations/` | Identidad y posteriormente LLM |
| `apps/api/tests/` | Pruebas críticas |
| `apps/client/lib/features/` | Funciones Flutter |
| `infra/` | Compose, proxy y guías de operación |
| `docs/` | Alcance, arquitectura, ADR, piloto y operación |
| `openspec/` | Configuración, cambios y especificaciones compartidas |

FastAPI permite componer aplicaciones mediante routers: https://fastapi.tiangolo.com/tutorial/bigger-applications/. PostgreSQL ofrece búsqueda textual: https://www.postgresql.org/docs/current/textsearch.html. La elección de utilizarlas aquí es una recomendación de diseño, no una garantía de rendimiento.

## 7. Modelo de datos mínimo

Separar convocatoria y oportunidad: un mismo anuncio puede contener varios puestos. No duplicar todo el PDF como si cada puesto fuese una convocatoria independiente.

| Entidad | Datos principales |
|---|---|
| Institución | id, nombre, sigla, tipo DREA/UGEL, activa |
| Convocatoria | id, institución, código/año, título, fuente_url, documento_url opcional, fecha publicación, fecha inicio, fecha fin, hora fin opcional, estado editorial, situación, verificado_en, verificado_por, versión, marcas de tiempo |
| Oportunidad | id, convocatoria_id, código de puesto opcional, título, TRABAJO/PRACTICA, área/especialidad, ubicación, modalidad opcional, vacantes nullable, requisitos resumidos |
| Usuario administrativo | id, firebase_uid único, rol, activo |
| Auditoría | actor, acción, entidad, id, instante, campos modificados y motivo |

No crear tablas de favoritos, WhatsApp, embeddings o conversaciones antes de aprobar esos cambios.

Reglas de fechas:

- Separar el estado editorial (BORRADOR, PUBLICADA, RETIRADA) de la situación administrativa (NORMAL, SUSPENDIDA, CANCELADA, CERRADA).
- El periodo se evalúa al consultar. No depender de un cron para esconder vencidas.
- Los plazos se interpretan en `America/Lima`; marcas de auditoría en UTC.
- Si la fuente da solo fecha final, almacenarla como fecha y conservar hora desconocida. Para el filtro diario se incluye ese día en Lima; la interfaz dice “vence el DD/MM; revisar horario en las bases”, nunca inventa una hora oficial.
- Si hay hora explícita, comparar el instante exacto. Definir límite inclusivo en especificación y probarlo.
- Una fecha inicial futura se muestra como PRÓXIMA; no como ABIERTA. Solo ABIERTA aparece por defecto.
- Fecha final desconocida permite borrador pero impide publicación en el núcleo propuesto.
- Una ampliación actualiza fechas con fuente, motivo y auditoría. Si se modifican fechas/requisitos/fuente de un registro publicado, vuelve a BORRADOR hasta republicación; el operador ve el aviso antes de guardar.
- El modelo mínimo comparte plazo entre puestos de una convocatoria. Si la muestra tiene periodos distintos por puesto, resolverlo explícitamente en la especificación antes de implementar ese caso.

Reglas de integridad:

- No publicar sin institución, fuente verificada, fechas coherentes y al menos una oportunidad con título, tipo, ubicación y especialidad/área.
- Vacantes desconocidas son null, no cero ni uno por defecto. Si se informan, deben ser enteros positivos.
- Institución convocante y ubicación del trabajo son campos diferentes. Una convocatoria DREA puede contener puestos en distintas ubicaciones.
- Código de convocatoria único dentro de institución/año cuando exista; si no existe, advertir candidatos duplicados por institución, título y fecha. La URL no es clave única, pues una página puede listar varios anuncios.
- Mantener `version` para rechazar ediciones sobre una versión antigua con 409; no sobrescribir cambios de otro operador silenciosamente.
- Detalle directo: BORRADOR/RETIRADA no se exponen públicamente (404). Vencida, próxima, suspendida o cancelada previamente publicada puede consultarse con estado visible y sin presentarla como abierta.
- La misma política de visibilidad y vigencia se utiliza en listado, detalle y consulta IA.

## 8. Contrato inicial de API

| Método y ruta | Función |
|---|---|
| GET `/health/live` | Proceso disponible |
| GET `/health/ready` | API y conexión a PostgreSQL listas |
| GET `/api/v1/instituciones` | Catálogo público habilitado |
| GET `/api/v1/oportunidades` | Texto, filtros, vigencia y paginación |
| GET `/api/v1/oportunidades/{id}` | Detalle sujeto a visibilidad |
| GET `/api/v1/admin/convocatorias` | Listado administrativo autenticado |
| POST `/api/v1/admin/convocatorias` | Crear borrador |
| PATCH `/api/v1/admin/convocatorias/{id}` | Editar con versión esperada |
| POST `/api/v1/admin/convocatorias/{id}/oportunidades` | Registrar puesto |
| PATCH `/api/v1/admin/oportunidades/{id}` | Editar puesto con control de versión del agregado |
| POST `/api/v1/admin/convocatorias/{id}/publicar` | Validar y publicar |
| POST `/api/v1/admin/convocatorias/{id}/estado` | Suspender, cancelar, cerrar o retirar con motivo |
| POST `/api/v1/consultas` | Etapa IA; mensaje → filtros y registros reales |

Lista: `items`, `page`, `page_size`, `total`; máximo 50 por página; orden estable por fecha e id. Entrada de texto limitada. Fechas ISO 8601; enumeraciones canónicas y documentadas. Errores: código, mensaje útil, detalles de validación y request_id sin secretos. Definir en OpenAPI los códigos 401, 403, 404, 409 y 422 relevantes. Mantener ejemplos de contrato alineados con la especificación.

## 9. Identidad y seguridad práctica

Público lee sin cuenta. Operador puede gestionar publicaciones; administrador puede gestionar usuarios y catálogos. Inicialmente se crean usuarios mediante procedimiento administrativo documentado, sin pantalla de alta ni registro ciudadano.

El cliente obtiene un ID token Firebase. El backend lo verifica y consulta `firebase_uid`, rol y activo en PostgreSQL; no confía en un rol enviado por el cliente. Verificación oficial: https://firebase.google.com/docs/auth/admin/verify-id-tokens.

Las pruebas locales usan emulador Firebase o dependencias sustituidas SOLO dentro del proceso de tests. No existe un bypass de autenticación habilitable en despliegue. Credenciales reales por variables de entorno fuera de Git; `.env.example` contiene nombres y valores inocuos.

Requerir HTTPS para el piloto expuesto, restringir orígenes, parametrizar consultas y limitar solicitudes/tamaño de entrada. Roles y auditoría se aplican en servicios, también si más adelante llega un importador. No almacenar postulantes, DNI ni CV. Probar permisos, filtración de borradores y edición concurrente.

## 10. IA: comportamiento y límites

Flujo propuesto: mensaje → adaptador LLM → objeto validado de intención/filtros → servicio de búsqueda existente → tarjetas renderizadas desde resultados.

El modelo no genera SQL, no escribe en la base, no crea enlaces ni completa fechas/vacantes. Solo recibe contexto necesario para extraer filtros; no tokens de usuarios ni datos administrativos. Los IDs, requisitos y URLs se toman del backend. Una explicación breve puede ser una plantilla, sin segunda generación libre.

Valores no reconocidos se aclaran o se muestran como filtro no resuelto. No ensanchar filtros silenciosamente para aparentar resultados. No afirmar elegibilidad de un postulante. Pedidos de OCR, normativa o contenido de PDF fuera de alcance se redirigen a la fuente.

Límites propuestos configurables: mensaje hasta 1.000 caracteres, una llamada normal al modelo por consulta, timeout de 10 segundos, sin reintento automático inicial; ante error se ofrece el buscador convencional. Limitar frecuencia y gasto desde backend. Registrar request_id, latencia, resultado y consumo cuando el proveedor lo reporte; no registrar texto personal completo por defecto.

El proveedor y modelo se eligen con una prueba de costo/calidad; el plan no fija tarifas no verificadas. Para operar IA se requiere un presupuesto explícito. Sin credencial, el buscador funciona y el módulo se muestra deshabilitado; los mocks se usan solo en tests.

Conjunto de evaluación: 40 consultas retenidas separadas de los ejemplos utilizados para ajustar el prompt. Incluir ambigüedad, sin resultados, canceladas, vencidas, horario límite, texto malicioso y filtros combinados. Medir extracción por campo y coincidencia exacta de filtros; meta inicial ≥85% de coincidencia exacta. Ningún resultado fuera de los devueltos por la búsqueda. Es una meta del piloto, no un resultado obtenido ni garantía para todas las consultas futuras.

pgvector se considera únicamente si la evaluación muestra errores que se deban a vocabulario/sinónimos y no a datos faltantes. Añadirlo requiere especificación propia, embeddings regenerables, filtros duros previos y una comparación con la búsqueda textual.

## 11. Capacidad y calendario

Capacidad nominal: 5 personas × 6 horas × 13 semanas = 390 horas-persona; 78 por integrante. No son 390 horas de programación.

Distribución propuesta por persona/semana: 3,5 h implementación y pruebas, 1 h coordinación/visita/revisión, 0,5 h evidencia/documentación y 1 h reserva para aprendizaje/incidencias. Totales: 227,5 h técnicas, 65 h coordinación, 32,5 h evidencia y 65 h reserva. Si una visita ocupa 2 horas, redistribuir esa semana sin superar las 6 horas; registrar tiempo real. Las reservas no autorizan añadir funciones por adelantado.

Estimación de planificación, no promesa: núcleo usable alrededor de semana restante 6; integración inteligente evaluada hacia semana 9; piloto, correcciones y transferencia semanas 10–13. Un hito usable debe existir desde semana 3. Revisar capacidad al cerrar semana 2 y después semanalmente.

Las semanas R1–R13 cuentan desde ahora. Si ya se completaron las primeras 3 del plan de 16, equivalen a S4–S16; confirmar fechas antes de llenar fichas.

| Semana restante | Resultado verificable | Cierre |
|---|---|---|
| R1 | Alcance piloto, muestra inicial, contratos y bootstrap | Otro compañero levanta API/BD/cliente; supuestos registrados |
| R2 | Modelo, migraciones y autenticación administrativa | Migración limpia; acceso autorizado y rechazado probado |
| R3 | Primer flujo vertical de registro/publicación/consulta | Un operador publica y el usuario ve un registro persistido |
| R4 | Filtros, paginación, detalle y fechas | Pruebas de vigencia y filtros; enlaces verificables |
| R5 | Correcciones, suspensión/cancelación, auditoría y edición segura | Historial trazable y borradores protegidos |
| R6 | Núcleo completo con datos reales revisados | Demostración con DREA; decide continuar IA o recuperar núcleo |
| R7 | Consulta natural a filtros y tarjetas | Adaptador real; sin dependencia de IA en búsqueda normal |
| R8 | Evaluación de IA y fallos; ensayo de despliegue | Métricas y degradación controlada; respaldo restaurado |
| R9 | Congelar funcionalidades | IA aceptada o deshabilitada; a lo sumo una ampliación pequeña si sobra capacidad |
| R10 | Piloto con usuarios | Tareas, tiempos, resultados y observaciones registrados |
| R11 | Correcciones del piloto y segunda verificación | Cero defectos críticos abiertos |
| R12 | Manuales, capacitación y transferencia | Otra persona ejecuta publicación y restauración con guía |
| R13 | Contingencia, informe y demostración final | Versión identificada, evidencias y limitaciones entregadas |

No trasladar la reserva de R13 a una integración nueva. Si R3 no tiene flujo vertical, reducir trabajo de interfaz y recuperar el núcleo. Si R6 no cierra el núcleo, retirar semántica, APK e importador y reevaluar el compromiso IA con el tutor.

## 12. Organización del equipo

Asignación propuesta, no cambio confirmado de roles anteriores:

| Integrante | Responsabilidad principal | Entregable inicial |
|---|---|---|
| Williams | Alcance, coordinación DREA, especificaciones y aceptación | Alcance, supuestos y escenarios del piloto |
| Henry | Entorno, CI, despliegue, respaldos e integración de identidad | Arranque reproducible y plan de hosting |
| Juanjo | Modelo, API, reglas de negocio y carga administrativa | Contrato, migraciones y flujo de publicación |
| Jhonathan | Datos, búsqueda, evaluación y después IA | Muestra verificada y casos de consulta |
| Elio | Flutter público y panel mínimo | Listado/detalle y formulario conectados a API |

La implementación administrativa se reparte entre Juanjo (backend), Elio (pantallas) y Henry (identidad). Williams revisa criterios y participa en pruebas, sin convertirse en cuello de botella de cada commit. Cada integrante debe comprender el código generado por su IA.

Una persona responsable por cambio OpenSpec, un revisor compañero y una rama corta. Coordinar especialmente migraciones, contratos y archivos compartidos. Compartir `openspec/` por Git aunque se utilicen asistentes distintos. Registrar la versión de OpenSpec acordada; añadir otras integraciones sin reinicializar ni reemplazar especificaciones existentes.

Evidencia semanal por persona: fecha, actividad real, horas, resultado, enlace a issue/PR/spec/captura/prueba y validación según ficha universitaria. Un commit por sí solo no demuestra seis horas. Visitas, reuniones y pruebas se anotan en filas separadas, sin horas ficticias ni firmas anticipadas.

## 13. Infraestructura y operación posterior

Desarrollo: PostgreSQL y API con Docker Compose; Flutter en el entorno local. Base distinta para tests. Repositorio con instrucciones que un segundo integrante ejecute desde un clon limpio. Si no está Docker, documentar la dependencia faltante y continuar con especificaciones; no afirmar arranque validado.

Piloto: un servidor Linux o servicio equivalente por confirmar; proxy HTTPS, cliente estático, API y PostgreSQL. Punto de partida para medir: 2 vCPU, 4 GB RAM y 40 GB SSD con LLM externo y sin OCR. Es una hipótesis de dimensionamiento, no infraestructura existente ni capacidad garantizada. Mantener PostgreSQL en red privada y copias fuera del mismo servidor.

Integración futura con DREA: inicialmente un enlace desde su sitio hacia el piloto; un subdominio requiere coordinación DNS. Tener una página institucional no demuestra acceso al servidor, a una API ni permiso para alojar esta aplicación. No acoplar el desarrollo a esos accesos.

Resolver responsable y presupuesto de hosting en R1–R2; ensayar despliegue a más tardar R8. Costos que deben cotizarse al elegir proveedor: servidor, backups, dominio si hiciera falta, solicitudes LLM y operación. No se asigna aquí un precio no comprobado. Evitar planes temporales como promesa de mantenimiento permanente.

Objetivos operativos del piloto propuestos: respaldo diario, hasta 24 h de pérdida máxima de datos (RPO), restauración objetivo en 4 h de atención (RTO), retención inicial de 7 copias diarias y acceso restringido. Probar estos objetivos y ajustarlos; no presentarlos como un SLA institucional ya acordado. Los horarios de soporte requieren responsable.

## 14. Aceptación y pruebas

Una tarea está terminada cuando cumple su escenario, pasa pruebas relevantes, fue revisada, puede demostrarse y tiene evidencia. Generar archivos o ver una pantalla con fixtures no cierra una función.

Pruebas obligatorias:

- Persistencia real tras reiniciar; migraciones desde base vacía.
- Registro → publicación → listado → detalle → cierre/cancelación y edición con nueva validación.
- Fuente obligatoria, fechas inválidas, vacantes desconocidas y varios puestos por anuncio.
- Reloj controlado para fecha/hora límite en Lima; futuras y vencidas nunca figuran como abiertas.
- Mismos filtros y política de visibilidad para búsqueda normal e IA.
- 401 sin identidad, 403 sin rol, usuarios inactivos, 404 de borradores/retiradas y 409 de edición concurrente.
- Interfaz adaptable, teclado, errores útiles y enlaces a fuente.
- IA con proveedor no disponible, salida inválida, entradas ambiguas y cero resultados fabricados en el conjunto evaluado.
- Restauración de respaldo en una base separada, comprobando registros.

Ensayo de rendimiento propuesto: 1.000 oportunidades sintéticas en entorno de prueba identificado, 20 usuarios virtuales de lectura durante 5 minutos, filtros/listado/detalle. Meta API p95 <2 segundos y errores <1%; separar arranque en frío y registrar hardware. No extrapolar ese ensayo a miles de usuarios ni mezclarlo con latencia del modelo. Objetivo IA p95 ≤10 segundos sujeto al proveedor y medido aparte.

Piloto propuesto con 5–10 usuarios disponibles y 5 tareas equivalentes antes/después. Medir tiempo, éxito, ayuda y facilidad percibida. Acordar instrumento y participantes con tutor; una muestra pequeña sirve para evaluación del piloto, no para generalizaciones poblacionales. Comparar contra el método actual sin dar respuestas previamente y documentar efectos de aprendizaje.

## 15. SDD con OpenSpec

SDD significa desarrollo guiado por especificaciones. Cada cambio conserva propuesta, escenarios de comportamiento, diseño y tareas; luego se implementa, verifica y archiva. OpenSpec es la herramienta de apoyo, Codex implementa y el equipo valida.

La documentación actual utiliza `$openspec-propose` en Codex, aunque muestra `/opsx:propose` como nombre general. Las invocaciones se escriben en el chat del asistente; los comandos `git` y `openspec --version` se ejecutan en terminal. Verificar la integración instalada antes de usar nombres: https://github.com/Fission-AI/OpenSpec y https://github.com/Fission-AI/OpenSpec/blob/main/docs/supported-tools.md.

Codex puede recibir reglas del repositorio en `AGENTS.md`; leer y conservar instrucciones existentes antes de ampliarlas: https://learn.chatgpt.com/docs/agent-configuration/agents-md. La extensión funciona en VS Code: https://learn.chatgpt.com/docs/codex/ide.

Backlog propuesto, ejecutado por cambios pequeños:

1. `bootstrap-willakuy`: arranque, estructura, configuración, health, prueba de conexión y CI básica. Sin dominio completo.
2. `catalogo-y-publicacion`: modelo, identidad, registro y primera consulta vertical; dividir en subcambios si supera una semana real.
3. `busqueda-y-detalle`: filtros, paginación y detalle.
4. `vigencia-y-auditoria`: flujos restantes, edición concurrente y trazabilidad; las validaciones básicas ya existen desde publicación.
5. `consulta-natural`: adaptador LLM, evaluación y controles de error.
6. `piloto-y-operacion`: despliegue, métricas, respaldos, manuales y aceptación.

No pedir a Codex que construya los seis cambios en una sola ejecución. Un cambio pequeño debe tener tareas de 30–90 minutos estimados y límites claros de archivos/contratos, ajustados por experiencia real.

## 16. Qué hacer ahora en VS Code

1. Abrir la carpeta real del repositorio WILLAKUY. Colocar este archivo en su raíz con el nombre `WILLAKUY_BASE_SDD_13_SEMANAS.md`.
2. En terminal integrada ejecutar las comprobaciones de solo lectura:

```bash
git status --short --branch
git branch --show-current
openspec --version
```

3. Si la rama es `feat/bootstrap-willakuy`, continuar allí. Si difiere o existen cambios, pedir a Codex inspeccionarlos; no borrar, hacer reset ni cambiar de rama automáticamente. No repetir `openspec init` porque todavía falten las herramientas de otros compañeros.
4. Abrir el chat de Codex con esa carpeta como proyecto y pegar el prompt A.
5. Revisar propuesta, diseño, escenarios y tareas que produzca; no basta leer solo `tasks.md`. Confirmar que bootstrap no contiene todo el producto.
6. Cuando la propuesta refleje esta base, pegar el prompt B para construir el primer incremento.

### Prompt A — preparar la especificación concreta

```text
Vamos a iniciar WILLAKUY con SDD y OpenSpec en este repositorio. Lee completo WILLAKUY_BASE_SDD_13_SEMANAS.md en la raíz. Es la propuesta de base para el horizonte de 13 semanas y distingue alcance técnico de pendientes institucionales.

Primero inspecciona, sin modificar, git status, rama, archivos, README, AGENTS.md aplicables, openspec/config.yaml si existe, especificaciones/cambios existentes y las skills de OpenSpec instaladas. No asumas que el repo está vacío. No reinicialices OpenSpec, no actualices globalmente herramientas y no reemplaces trabajo existente. No muestres secretos.

Mi último estado conocido era feat/bootstrap-willakuy y OpenSpec configurado para Codex, pero comprueba el estado real. Si encuentras trabajo compatible, continúa sobre él; documenta contradicciones concretas. Resuelve decisiones reversibles con el menor cambio y pregunta solo si una incompatibilidad impide continuar sin perder trabajo o cambiar el producto.

Utiliza la skill openspec-propose disponible, o el flujo equivalente documentado por la instalación, para crear o completar el cambio bootstrap-willakuy. Lee la ayuda local si la sintaxis difiere; no inventes comandos. Esta ejecución es de especificación: crea los artefactos y documentación necesarios, sin implementar todavía el producto.

Contexto: equipo de 5, 6 h semanales cada uno, 13 semanas; núcleo de convocatorias/trabajo/prácticas, carga manual verificada y fuente oficial; Flutter web, FastAPI, PostgreSQL, SQLAlchemy/Alembic, autenticación Firebase solo administrativa y monolito modular. IA acotada después del núcleo. No incorporar OCR, RAG, WhatsApp, alertas, Firestore, Redis, microservicios, pgvector ni LangGraph en bootstrap.

Produce o actualiza sin duplicar:
- Contexto de producto y límites en la configuración OpenSpec según su esquema instalado.
- docs/alcance-mvp.md, docs/arquitectura.md, docs/plan-13-semanas.md y docs/supuestos-pendientes.md con el detalle útil de la base.
- ADR breves para monolito modular, PostgreSQL único, carga manual y web primero.
- Propuesta, diseño, especificaciones con escenarios comprobables y tareas para bootstrap-willakuy, según la estructura real de OpenSpec.
- AGENTS.md solo si corresponde: conservar reglas existentes e incorporar comandos de verificación, respeto de specs, límites de alcance y prohibición de secretos/fixtures en producción.

Bootstrap debe limitarse a estructura mínima, API con health/live y health/ready, configuración por entorno, PostgreSQL con Compose, base de Alembic, cliente Flutter con pantalla de conexión real a health, documentación de arranque y CI básica. No crear pantallas del dominio, tablas especulativas ni integraciones LLM todavía. Un segundo compañero debe poder reproducir el arranque.

Incluye escenarios para BD no disponible, configuración inválida y cliente con error de conexión. Descompón las tareas para 1 semana de trabajo real, sin prometer que la IA elimina el tiempo de prueba. Mantén nombres/rutas existentes si ya son razonables.

Valida los artefactos con los comandos disponibles en esta instalación. Finaliza mostrando qué existe, qué cambiaste, alcance exacto de bootstrap, tareas, dudas institucionales que no bloquean y el siguiente comando real para implementar. No hagas commit, push ni despliegue en esta ejecución.
```

### Prompt B — construir el primer incremento

```text
Implementa únicamente el cambio bootstrap-willakuy conforme a sus artefactos revisados, usando la skill openspec-apply o el equivalente de esta instalación. Antes de editar, lee AGENTS.md, propuesta, diseño, escenarios, tareas y estado Git actual.

Conserva el alcance: API/health/configuración, PostgreSQL/Compose, base de migraciones, cliente Flutter mínimo conectado a la API, CI y README de arranque. No implementes por adelantado convocatorias, autenticación productiva, IA ni otros cambios. No crees código vacío para funciones futuras.

Avanza tarea por tarea, ejecuta las comprobaciones necesarias y marca como completas solo las realmente verificadas. Comprueba health/ready con PostgreSQL disponible y no disponible, y la conexión del cliente sin respuestas hardcodeadas. Mantén credenciales fuera de Git. Si una dependencia falta, reporta el bloqueo preciso y continúa las tareas independientes; no inventes resultados ni solicites acceso a servicios innecesarios para bootstrap.

Al finalizar, informa archivos cambiados, comandos ejecutados con sus resultados, tareas pendientes y cómo levantar/verificar el incremento desde la terminal integrada de mi VS Code. No hagas commit, push, merge ni despliegue. Deja el diff listo para revisión del equipo.
```

Tras la revisión del incremento, realizar commit/PR con archivos revisados, integrar la rama de base y hacer que los compañeros actualicen su clon. Cada uno podrá configurar su asistente sobre las mismas especificaciones. El siguiente cambio se propone con el flujo completo de registro, publicación y consulta, no con toda la plataforma.

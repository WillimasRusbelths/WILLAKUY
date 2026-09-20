# Alcance del MVP de WILLAKUY

## Estado y propósito

Este documento fija la base técnica propuesta para las 13 semanas restantes. No
representa aprobación institucional de DREA ni de una UGEL. WILLAKUY será un
piloto de consulta de convocatorias y oportunidades de trabajo y prácticas
publicadas por un conjunto explícito de instituciones participantes.

El producto ayuda a encontrar registros verificados y llegar a su publicación
oficial. No reemplaza las bases de una convocatoria, no postula por la persona y
no certifica que alguien sea elegible.

## Alcance institucional

- Piloto propuesto: DREA y, como máximo, una UGEL que acepte participar.
- La lista de instituciones y la cobertura efectiva serán configurables y
  visibles. No se prometerá cobertura regional completa.
- No se asume una API, base de datos, servidor, subdominio ni operador de DREA.
- Los tipos iniciales son `TRABAJO` y `PRACTICA`. Si una fuente no ofrece
  prácticas, la interfaz mostrará un estado vacío en lugar de inventar datos.

## Núcleo obligatorio

1. Consulta pública sin cuenta.
2. Listado paginado, búsqueda textual y filtros combinables por institución,
   tipo, ubicación y área o especialidad; modalidad solo cuando la fuente la
   informe.
3. Detalle con convocatoria, puesto, requisitos resumidos, vacantes conocidas,
   fechas, estado, fuente oficial y última verificación.
4. Identidad administrativa y autorización comprobadas por el backend desde la
   primera escritura del dominio.
5. Registro manual de convocatorias y oportunidades, edición, publicación,
   suspensión, cancelación, cierre y retiro.
6. Validaciones de publicación, control de duplicados, versiones y auditoría.
7. Estados de carga, vacío, error, reintento y vigencia en el cliente.
8. Arranque reproducible, pruebas críticas, respaldo/restauración y manuales
   breves de operación.

La autenticación administrativa usará Firebase Auth solo como identidad. Los
roles, el estado del operador y los datos del producto vivirán en PostgreSQL; no
se usará Firestore como segunda fuente de verdad.

## Fuente y operación

El flujo previsto es: publicación oficial → revisión del operador → registro en
borrador → contraste de campos y enlace → publicación → revisión de cambios →
actualización con trazabilidad. El sistema conoce una publicación porque un
operador la registra; ni la IA ni el bootstrap descubren convocatorias.

Cada publicación conservará la URL oficial y, cuando exista, la URL del documento.
El backend no descargará URLs arbitrarias. Los datos sintéticos se limitarán a
tests identificados y nunca se presentarán como publicaciones reales.

Se propone analizar 20–30 publicaciones representativas y aspirar a un máximo de
50 convocatorias verificadas en el piloto, únicamente si existen y el equipo
puede sostener su actualización. La frecuencia inicial sugerida es revisar las
fuentes cada día hábil; responsable y frecuencia requieren acuerdo institucional.

## IA posterior al núcleo

Después de estabilizar búsqueda y datos, una consulta natural podrá convertirse
en filtros validados y ejecutar el mismo servicio de búsqueda. Los títulos,
fechas, enlaces y resultados siempre procederán del backend. La IA no generará
SQL, no leerá PDFs, no decidirá elegibilidad y no ampliará filtros en silencio.

Su entrega depende de proveedor, presupuesto y una evaluación retenida de 40
consultas con meta inicial de al menos 85 % de coincidencia exacta de filtros. Si
no supera la puerta de calidad, el buscador convencional seguirá siendo el
entregable y el módulo se declarará experimental o pendiente.

## Ampliaciones condicionadas

Como máximo una ampliación pequeña podrá considerarse al congelar funciones en
la semana R9, solo con capacidad medida: importación CSV con previsualización,
APK Android o búsqueda semántica evaluada. No desplazan pruebas ni piloto.

## Fuera de alcance del horizonte

Resoluciones, OCR, RAG documental, scraping, sincronización automática con DREA o
todas las UGEL, WhatsApp, alertas, favoritos, cuentas ciudadanas, postulaciones,
CV, adjudicación, pagos, iOS, tienda de aplicaciones, modo offline, alta
disponibilidad y hosting permanente no acordado. También quedan fuera Redis,
microservicios, Kubernetes, pgvector y LangGraph salvo un cambio futuro separado
con evidencia que lo justifique.

## Alcance exacto del bootstrap

`bootstrap-willakuy` crea solo la estructura mínima, configuración por entorno,
los health checks de API, PostgreSQL con Compose, una base vacía de Alembic, una
pantalla Flutter que consulta realmente la API, documentación de arranque y CI
básica. No crea tablas ni pantallas del dominio, autenticación Firebase,
integraciones LLM, datos reales, despliegue o automatización de fuentes.

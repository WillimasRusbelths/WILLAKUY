# Williams · 2.2: Explorar y ficha del catálogo HTTP

## Resultado

Explorar y la ficha compartida consumen el catálogo de Juanjo. `main.dart` inyecta
`HttpCatalogoRepository` con el mismo `API_BASE_URL` y cliente HTTP de la consulta.
No usa publicaciones ficticias ni un catálogo simulado en producción. Se conserva
el estilo azul medianoche, blanco y gris de la portada 1.7.

| Función | Comportamiento |
| --- | --- |
| Explorar | Filtros por texto (hasta 200 caracteres), tipo, año y UGEL combinados por AND; opciones del servidor. |
| Listado | Página desde uno, 20 registros, total, vacío válido incluso fuera de rango; no inventa filas. |
| Reintento | Conserva filtros y página aplicados aunque el usuario edite el borrador. Guarda de envío durante carga. |
| Ficha | Fecha y fuente actuales, publicaciones relacionadas verificadas y navegación de retorno. |
| Desde cita | Resuelve documento_id + versión sin equiparar IDs; conserva página, pasaje y PDF citado, incluso si falla la ficha. |
| Otra versión | Indica la diferencia y mantiene separados los enlaces del PDF histórico y de la ficha actual. |
| Portada | Publicaciones recientes reales, hasta tres de la primera página ordenada por el servidor; carga, vacío y error con reintento. |
| Fallos | Distingue 404/422/503; preserva código e id_solicitud sin mostrar mensajes internos arbitrarios. |

El adaptador valida forma y metadatos: hash SHA-256, fecha existente, identidad,
URL HTTP(S) sin credenciales, paginación, opciones y relaciones no anidadas. Rechaza
respuestas incoherentes. No infiere relaciones, vigencia de plazas ni hechos desde
el texto. Sin cambios del backend, contrato compartido ni dependencias de Flutter.

## Contrato contrastado

- Contrato #69: `42976908e0080f91ea0e865a04056dcaa0bef60d`.
- API #70: `1d5f07b0f1412f116cff827679af45666bf49375`.
- Referencias: `docs/api/catalogo-piloto-interface.md` y
  `docs/api/catalogo-piloto.openapi.yaml` en esas ramas de Juanjo.
- Rutas GET: `/api/v1/publicaciones`, `/opciones`, `/{publicacion_id}` y
  `/desde-documento?documento_id=...&version=...` bajo la raíz de publicaciones.
- El cuerpo usa `fecha_publicacion`, `fuente_url`, `relacionadas` y `ugel: null`
  para alcance general. `q` se omite si está vacío. No se renombra el contrato.

La implementación anterior de la interfaz era independiente y usaba un puerto de
presentación pendiente de 2.1. Ese bloqueo queda resuelto por los PR #69 y #70. El
fallback `CatalogoPendiente` solo permanece para construcciones de app sin repositorio
inyectado (compatibilidad de pruebas); el arranque real inyecta el adaptador HTTP.

## Validación local

Flutter 3.35.7 / Dart 3.9.2, lockfile sin cambios, `CI=true` y analítica deshabilitada:

- `flutter analyze --no-pub`: limpio.
- `flutter test --no-pub --reporter expanded`: **110 pruebas aprobadas**.
- Veinte pruebas nuevas del transporte: cuatro rutas, UTF-8 y parámetros codificados,
  filtros, histórico a actual, 404/422/503, validación de entradas sin HTTP, metadatos
  malformados, campos extra, fechas, URLs, opciones duplicadas, timeout y fallo de red.
- Se conserva la cobertura de widgets de anchos 320/390/1440 y texto ampliado 1.6,
  paginación, borrador/reintento, fuente original, relacionadas y regreso al catálogo.
- Ruff y compilación sintáctica del runner de integración comprobados.
- Las capturas previas ilustran el diseño con datos sintéticos de test; no sustituyen
  la aceptación HTTP ni representan contenido del catálogo real.

## Aceptación integrada reproducible

La sesión local no tiene PostgreSQL ni navegador ejecutable. Se añade el job
`catalogo_flutter` en GitHub Actions para verificar **API, PostgreSQL y Flutter reales**.
Obtiene el backend exacto de #70 en un checkout separado, instala su lockfile y ejecuta
`tecnologia.infra.acceptance_catalogo_flutter`. No fusiona esos archivos en la rama
Flutter ni altera el backend de la regresión histórica. La CI existente se conserva.

El runner crea una base PostgreSQL 16 temporal propia, migra hasta el catálogo,
siembra 22 publicaciones públicas, una privada y una versión histórica revisada.
Solo son fixtures sintéticas. Usa el recuperador SQL sin E5 ni llamadas a OCR/Groq.

Comprueba recientes, filtros AND, paginación real de 20, ficha y fuente exacta,
relaciones, vacío, caída real de DB 503 y recuperación con la consulta original,
resolución histórica a ficha actual, 404 indistinguible para privado/inexistente,
422 y el acceso a ficha desde evidencia recuperada de generación no disponible.
Las navegaciones a fuentes example.org se capturan con respuesta controlada de
prueba: acredita la URL solicitada, no la representación de un PDF institucional.

El artefacto `evidencia-catalogo-2-2` contiene `resultado.json`, commits de ambas
partes y capturas del navegador; `apto` solo se marca true al terminar todos los
casos. El resultado efectivo de Actions se registra en el PR #67. Una suite de
transporte con dobles no se presenta como aceptación de SQL o navegador.

## Capturas del diseño anterior (solo datos de prueba)

| Escritorio | Móvil |
| --- | --- |
| ![Explorar escritorio](evidencia-williams-2-2/web-explorar.png) | ![Explorar móvil](evidencia-williams-2-2/movil-explorar.png) |
| ![Ficha escritorio](evidencia-williams-2-2/web-ficha.png) | ![Ficha móvil](evidencia-williams-2-2/movil-ficha.png) |

## Revisión y cierre

Entrega de implementación y evidencia para revisión conjunta. Elio consolida
`tasks.md`; no se marca cierre conjunto ni se fusiona a main desde esta tarea.
El despliegue público, Android y seguimientos mantienen sus tareas 1.8, 2.3 y 3.3.
Los PR de backend siguen abiertos: la aceptación fija sus commits sin afirmar que
ya están integrados en main. El PR #68 de Android debe incorporar después esta
actualización del cliente, preservando su configuración HTTPS.

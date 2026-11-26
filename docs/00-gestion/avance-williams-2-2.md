# Williams · avance 2.2: Explorar y ficha compartida

## Alcance entregado

Construcción independiente del frontend sobre el PR #62, commit
`b55710367df15d610c0578d25a306a6ec9270965`, sin incluir el lote de Elio del PR #66.
Mantiene Flutter 3.35.7, lockfile, paleta azul medianoche/blanco/gris y consulta de 1.7.

- Explorar habilitado en navegación de escritorio y móvil.
- Consulta por texto y filtros de tipo, año y UGEL, opciones suministradas por el repositorio.
- Aplicación explícita de filtros, limpieza, paginación, carga, vacío y error con reintento.
- El reintento y cambio de página conservan filtros aplicados aunque se edite el borrador.
- Guarda de concurrencia para botón, Enter y paginación; conservación del estado al navegar.
- Ficha compartida con fecha, fuente y publicaciones relacionadas navegables.
- Acceso Ver publicación desde las fuentes de una respuesta, incluidas fuentes de un fallo
  de generación; [1] sigue resaltando la evidencia y Abrir PDF conserva su acción.
- Desde una cita se transportan documento y versión a un método de resolución separado:
  no se supone que documento_id sea el ID de publicación. El pasaje, página y PDF originales
  quedan visibles incluso si falla la ficha. Si cambia la versión se indica expresamente.

## Dependencia de 2.1

Al revisar el 26 de noviembre de 2026 no se encontró contrato de catálogo en el OpenAPI
vigente ni en los PR abiertos. El PR #63 (`0944c87b2156c935db0e5a7931ec87c6856f1740`)
es 1.5: persistencia y recuperación SQL; no define el catálogo de 2.1.

`CatalogoRepository` y sus modelos son un puerto de presentación **provisional**;
no constituyen un contrato HTTP aprobado. El cliente de producción usa
`CatalogoPendiente`, que muestra un mensaje de preparación: no devuelve listas sintéticas,
no usa un mock HTTP ni llama endpoints inventados. La inyección de datos solo se usa en tests.

Para completar 2.2 con Juanjo hay que contrastar:

| Acuerdo de 2.1 | Conexión pendiente en Flutter |
| --- | --- |
| Rutas y cuerpos de listado/detalle, filtros y opciones | Adaptador HTTP, validación de respuestas y pruebas de transporte sobre ejemplos acordados. |
| Paginación, estados y errores 404/422/503 | Conservar distinción entre vacío, inexistente/privado y fallo técnico. |
| Identidad estable de publicación y documento/versión de una cita | Implementar `desdeDocumento` sin equiparar IDs o resolver por títulos. |
| Fecha, fuente, versión y relaciones/correcciones revisadas | Mostrar metadatos del servidor sin inferir vigencia ni relaciones desde el texto. |

Después: conectar el adaptador al mismo `API_BASE_URL`, probar con el catálogo real y
verificar navegación a fichas desde citas/relacionadas y apertura exacta de fuentes.
Publicaciones recientes de la portada sigue sin datos hasta este acuerdo. Android,
seguimientos y avisos conservan sus propias tareas. No se marca 2.2 completada.

## Validación

- `flutter analyze --no-pub`: sin incidencias.
- `flutter test --no-pub --reporter expanded`: **90 pruebas aprobadas**, 10 nuevas de 2.2.
- `flutter build web --no-pub --release --no-web-resources-cdn --dart-define=API_BASE_URL=http://127.0.0.1:8000`: aprobado.
- Anchos de pruebas: 320, 390 y 1440; texto móvil ampliado a 1.6.
- Fuentes externas verificadas mediante el adaptador de plataforma controlado en test:
  URL de cita histórica y URL actual se abren por separado, sin reescribir la primera.
- `flutter test --no-pub --update-goldens test/visual_catalogo.dart`: cuatro capturas
  del motor Flutter con fuentes locales y datos sintéticos exclusivos de test.
- No se atribuye aceptación de un catálogo real ni captura de teléfono/navegador.
- Comandos ejecutados con `CI=true`, analítica deshabilitada y dependencias existentes.

## Capturas de referencia

| Escritorio | Móvil |
| --- | --- |
| ![Explorar escritorio](evidencia-williams-2-2/web-explorar.png) | ![Explorar móvil](evidencia-williams-2-2/movil-explorar.png) |
| ![Ficha escritorio](evidencia-williams-2-2/web-ficha.png) | ![Ficha móvil](evidencia-williams-2-2/movil-ficha.png) |

Las publicaciones DEMO pertenecen únicamente al repositorio de pruebas de las capturas;
la app de producción no las presenta como datos disponibles. Revisión conjunta, integración
de dependencias y actualización de `tasks.md` permanecen pendientes; sin merge a main.

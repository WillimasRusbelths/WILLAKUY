# Williams · tarea 1.7 del piloto en la nube

## Resultado y alcance

Implementación de la portada y consulta Flutter basada en el modelo elegido por
Williams: azul medianoche, blanco y gris pizarra. Base remota: rama del PR #60,
commit `351b713b73330afab81c766dea4558b712a6b221`. El contrato HTTP se contrastó con
`docs/api/piloto-nube-documental-interface.md` del PR #61, commit
`ffda5b5f5027861f08ccf0f6b2a0f797e74e69a1`. Esto no atribuye conformidad a otros integrantes.

La app abre Consultar con un buscador y una sola acción de envío. El modo Fragmentos
se conserva en el menú de opciones de una consulta. Mantiene
validación, guardas de concurrencia, consultas literales, abstención, descarte de
respuestas tardías y reintento de la pregunta y operación originales. Las fuentes
se muestran con página, fragmento, URL y apertura del original. Se mantiene el
desplazamiento a la fuente y resaltado al tocar una cita [1]. Plazas conserva su listado, filtros, paginación y detalle SQL.
La navegación mantiene el borrador al cambiar de sección. Tras enviar, la pregunta
se conserva arriba y el campo para continuar queda vacío y fijado al pie. SIDWARI abre el
seguimiento oficial en `https://sidwari.dreayacucho.gob.pe/seguimiento`.

La maquetación prevé escritorio y ancho móvil. Los ejemplos rellenan el campo;
la persona decide cuándo consultar. La portada conserva el bloque Publicaciones recientes con un estado vacío honesto.
Explorar, Seguimientos y la campana mantienen su lugar visual y están deshabilitados
con la indicación Próximamente. No se simulan publicaciones ni avisos.
Android instalable, catálogo, seguimiento y campana siguen en 2.2, 2.3 y 3.3.
El cliente no incorpora modelos locales ni credenciales de Mistral/Groq.

## Validación ejecutada

Entorno: Flutter 3.35.7, Dart 3.9.2, Linux. Se verificó el SHA-256 del SDK contra
el manifiesto oficial antes de instalarlo. Dependencias restauradas con el lockfile
existente y comprobación de hashes; no se actualizó `pubspec.lock`.

- `flutter pub get --offline --enforce-lockfile`: aprobado tras preparar la caché.
- `flutter analyze --no-pub`: sin incidencias.
- `flutter test --no-pub --reporter expanded`: 80 pruebas aprobadas.
- `flutter build web --no-pub --release --no-web-resources-cdn --dart-define=API_BASE_URL=http://127.0.0.1:8765`: aprobado.
- `flutter test --no-pub --update-goldens test/visual_capture.dart`: seis capturas
  renderizadas por el motor Flutter, con fuentes locales y repositorio sintético
  exclusivo de pruebas. No son imágenes generadas ni fotografías de un teléfono.

Las nuevas pruebas recorren anchos 320, 390 y 1440, ejemplos sin envío implícito,
respuesta y apertura de la URL exacta mediante el adaptador de plataforma
controlado; también carga, fallo con fuentes, abstención, reintento y navegación
con conservación del borrador. Se verifican también citas que resaltan su fuente,
el compositor al pie, las cuatro posiciones de navegación (dos aún deshabilitadas)
y volver al inicio mientras una solicitud está pendiente sin publicar su resultado tardío.
La regresión de plazas entra explícitamente en
su sección porque la portada inicial ahora es documental.

La ejecución [45826231512](https://github.com/WillimasRusbelths/WILLAKUY/actions/runs/45826231512)
terminó en verde para el código `7af3181a7a13ebb088ce770bef3b511aef5c5065`
(merge de prueba `1a6e86e9f242d0bb80b4a4f6993bb83b401717a1`). Specs e integration
aprobados: 744 pruebas Python y 71 subtests, 80 pruebas Flutter, análisis y
compilación web, Chromium con API/PostgreSQL, doble envío, fallos y recuperación,
corpus S5, respaldo/restauración S6, contenedor y Compose. El artefacto
`evidencia-s1` tiene ID `15120632153`.

Las capturas adjuntas proceden del motor Flutter; la regresión de navegador se
verificó en Actions. Los ensayos heredados de E5 solo acreditan regresión del
repositorio: no incorporan modelos locales al nuevo piloto. La integración real
SQL/Mistral/Groq y la aceptación pública pertenecen a 1.4–1.6 y 1.8–1.9; el teléfono
real corresponde a 2.3. Esta actualización solo modifica documentación y conserva
el código verificado.

En la revisión visual del 26 de noviembre se empleó `CI=true` y
`FLUTTER_SUPPRESS_ANALYTICS=true`: el modo CI evita que el detector de entorno
del SDK consulte metadatos de instancia; el acceso inicial quedó bloqueado por
la revisión automática antes de adoptar esta configuración.

## Capturas

| Escritorio · 1440 × 1000 | Ancho móvil · 390 × 1000 |
| --- | --- |
| ![Inicio web](evidencia-piloto-williams-1-7/web-inicio-revisado.png) | ![Inicio móvil](evidencia-piloto-williams-1-7/movil-inicio-revisado.png) |
| ![Consulta web](evidencia-piloto-williams-1-7/web-consulta-revisado.png) | ![Consulta móvil](evidencia-piloto-williams-1-7/movil-consulta-revisado.png) |
| ![Fallo con evidencia web](evidencia-piloto-williams-1-7/web-fallo-revisado.png) | ![Fallo con evidencia móvil](evidencia-piloto-williams-1-7/movil-fallo-revisado.png) |

## Coordinación y revisión

Se entrega la implementación y su evidencia para revisión. Elio coordina el
checklist de OpenSpec: no se marcó 1.7 como terminada ni se atribuyó aprobación
conjunta. Los PR #60/#61 conservan sus autores y archivos; esta entrega incluye
el cliente Flutter, su documentación y la adaptación de sus recorridos de aceptación. La integración en main no se realiza aquí.

## Corrección de fidelidad visual · 26 de noviembre de 2026

Se contrastaron las capturas anteriores con la imagen elegida por Williams. Se
corrigieron las diferencias de presentación: fondo blanco, cabecera horizontal
con Consultar/Explorar/Plazas/Seguimientos, tipografía y buscador sin selector ni
botón redundante, ejemplos compactos, bloque Publicaciones recientes y accesos
inferiores. La respuesta usa una pregunta en una banda superior, citas [1], fuente
en una tarjeta azul clara y campo fijo para continuar. El botón Volver restaura
la portada. El catálogo real continúa en 2.2 y no se inventan filas para rellenarlo.

## Corrección del recorrido de GitHub Actions

La ejecución 45822573937 aprobó las pruebas Flutter y la compilación, pero falló
al buscar Ver detalle en la portada: el recorrido anterior suponía Plazas como
pantalla inicial. Se actualizan los runners de aceptación, corpus y restauración
para entrar explícitamente en Plazas y Consultar. La búsqueda de fragmentos puede
seleccionarse antes de enviar desde el menú Modo de consulta, sin llamar al generador.
Se mantiene la comprobación del GET y de las mismas fuentes, páginas, versiones,
abstención, fallos y recuperación. El compositor vacío se rellena antes del doble
envío y de la caída de API; el reintento sigue contrastando la consulta original.

Validación local de esta corrección: análisis Flutter sin incidencias, 79 pruebas
aprobadas, Ruff y compilación sintáctica de los tres runners aprobados. El resultado
de la aceptación con servicios reales corresponde a la nueva ejecución de Actions.

La ejecución 45824399974 superó el recorrido inicial y detectó un segundo fallo
en la accesibilidad del compositor después del primer envío: el formulario se
reubicaba con el mismo GlobalKey y el DOM web quedaba sin sus controles hijos.
Se asigna un formulario distinto a cada ubicación, compartiendo el borrador, y
se añade una prueba de semántica y segundo envío. Validación local: 80 pruebas
Flutter aprobadas. Se conserva la etiqueta Consulta documental y el diseño.

## Conformidad del consumidor Flutter · 26 de noviembre de 2026

Por encargo de Williams se contrastó el contrato del PR #61, commit
`ffda5b5f5027861f08ccf0f6b2a0f797e74e69a1`, con el cliente y sus pruebas.
Se registra conformidad técnica del consumidor HTTP Flutter para este contrato;
no constituye aprobación global del OCR, SQL o despliegue ni revisión conjunta.

| Contrato público | Evidencia del consumidor |
| --- | --- |
| GET buscar: consulta, resultados, límite 1–5 y lista vacía | `HttpConsultaRepository.buscar` valida la consulta devuelta, límite, hash, página desde uno, URL y puntuación finita; no depende de la escala del proveedor. |
| POST respondida y sin_evidencia | Se validan IDs únicos, referencias de las afirmaciones y fuentes; la abstención exige listas vacías. |
| 422, 429 GENERACION_OCUPADA, 503 GENERACION_NO_DISPONIBLE y 504 GENERACION_AGOTADA | El adaptador distingue códigos; 429 exige fuentes vacías y 503/504 conservan evidencia verificable. Los widgets permiten reintentar la consulta original. |
| Disponibilidad 200/503 | El contrato no exige sondeo previo en Flutter; buscar conserva el manejo de 503 y reintento. La disponibilidad del nuevo perfil SQL se acepta en 1.5/1.8. |
| Metadatos y plazas | Se conserva documento, versión, página y URL original; Plazas sigue usando su API SQL. |

Referencias: `tecnologia/app/lib/data/http_consulta_repository.dart`,
`tecnologia/app/test/documentos_responder_test.dart` y
`tecnologia/app/test/piloto_portada_test.dart`. Las pruebas HTTP usan proveedores
controlados; la ejecución de navegador citada verifica la regresión con servicios
reales existentes, no una llamada a Groq/Mistral.

## Entrega para revisión

Se inspeccionaron capturas de inicio de escritorio y consulta móvil: jerarquía,
paleta, buscador, fuente y compositor corresponden a la dirección visual elegida.
Esto es revisión técnica de capturas, no aprobación visual final de Williams ni
prueba en un teléfono. Las publicaciones vacías y funciones futuras deshabilitadas
siguen siendo intencionales y no bloquean el alcance de 1.7.

La implementación queda entregada para revisión en el PR #62. Quedan la valoración
visual final de Williams, la revisión conjunta y la consolidación de `tasks.md` por
Elio. No se marca la tarea cerrada ni se fusionan los PR #60, #61 o #62.

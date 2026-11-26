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
- `flutter test --no-pub --reporter expanded`: 78 pruebas aprobadas.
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

El navegador de esta sesión no pudo ejecutarse por las restricciones de sockets
del entorno. Las capturas proceden del motor de pruebas de Flutter. No se atribuye
aceptación en navegador, teléfono, backend SQL ni proveedores reales a esta entrega.
Esa integración del piloto se comprueba en 1.8/1.9 y la prueba Android en 2.3.
No se ejecutaron suites Python porque no se modificó el backend ni los contratos.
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
conjunta. Los PR #60/#61 conservan sus autores y archivos; esta entrega se limita
al cliente Flutter y su documentación. La integración en main no se realiza aquí.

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

# Williams · tarea 1.7 del piloto en la nube

## Resultado y alcance

Implementación de la portada y consulta Flutter basada en el modelo elegido por
Williams: azul medianoche, blanco y gris pizarra. Base remota: rama del PR #60,
commit `351b713b73330afab81c766dea4558b712a6b221`. El contrato HTTP se contrastó con
`docs/api/piloto-nube-documental-interface.md` del PR #61, commit
`ffda5b5f5027861f08ccf0f6b2a0f797e74e69a1`. Esto no atribuye conformidad a otros integrantes.

La app abre Documentos en Respuesta con citas. Conserva el modo Fragmentos,
validación, guardas de concurrencia, consultas literales, abstención, descarte de
respuestas tardías y reintento de la pregunta y operación originales. Las fuentes
se muestran con página, fragmento, URL y apertura del original. Se mantiene el
diálogo de cita. Plazas conserva su listado, filtros, paginación y detalle SQL.
La navegación mantiene el borrador al cambiar de sección. SIDWARI abre el
seguimiento oficial en `https://sidwari.dreayacucho.gob.pe/seguimiento`.

La maquetación prevé escritorio y ancho móvil. Los ejemplos rellenan el campo;
la persona decide cuándo consultar. La portada no simula publicaciones recientes,
catálogo ni avisos. En su lugar explica cómo preguntar, revisar y comprobar.
Android instalable, catálogo, seguimiento y campana siguen en 2.2, 2.3 y 3.3.
El cliente no incorpora modelos locales ni credenciales de Mistral/Groq.

## Validación ejecutada

Entorno: Flutter 3.35.7, Dart 3.9.2, Linux. Se verificó el SHA-256 del SDK contra
el manifiesto oficial antes de instalarlo. Dependencias restauradas con el lockfile
existente y comprobación de hashes; no se actualizó `pubspec.lock`.

- `flutter pub get --offline --enforce-lockfile`: aprobado tras preparar la caché.
- `flutter analyze --no-pub`: sin incidencias.
- `flutter test --no-pub --reporter expanded`: 76 pruebas aprobadas.
- `flutter build web --no-pub --release --no-web-resources-cdn --dart-define=API_BASE_URL=http://127.0.0.1:8765`: aprobado.
- `flutter test --no-pub --update-goldens test/visual_capture.dart`: seis capturas
  renderizadas por el motor Flutter, con fuentes locales y repositorio sintético
  exclusivo de pruebas. No son imágenes generadas ni fotografías de un teléfono.

Las nuevas pruebas recorren anchos 320, 390 y 1440, ejemplos sin envío implícito,
respuesta y apertura de la URL exacta mediante el adaptador de plataforma
controlado; también carga, fallo con fuentes, abstención, reintento y navegación
con conservación del borrador. La regresión de plazas entra explícitamente en
su sección porque la portada inicial ahora es documental.

El navegador de esta sesión no pudo ejecutarse por las restricciones de sockets
del entorno. Las capturas proceden del motor de pruebas de Flutter. No se atribuye
aceptación en navegador, teléfono, backend SQL ni proveedores reales a esta entrega.
Esa integración del piloto se comprueba en 1.8/1.9 y la prueba Android en 2.3.
No se ejecutaron suites Python porque no se modificó el backend ni los contratos.

## Capturas

| Escritorio · 1440 × 1000 | Ancho móvil · 390 × 1000 |
| --- | --- |
| ![Inicio web](evidencia-piloto-williams-1-7/web-inicio.png) | ![Inicio móvil](evidencia-piloto-williams-1-7/movil-inicio.png) |
| ![Consulta web](evidencia-piloto-williams-1-7/web-consulta.png) | ![Consulta móvil](evidencia-piloto-williams-1-7/movil-consulta.png) |
| ![Fallo con evidencia web](evidencia-piloto-williams-1-7/web-fallo.png) | ![Fallo con evidencia móvil](evidencia-piloto-williams-1-7/movil-fallo.png) |

## Coordinación y revisión

Se entrega la implementación y su evidencia para revisión. Elio coordina el
checklist de OpenSpec: no se marcó 1.7 como terminada ni se atribuyó aprobación
conjunta. Los PR #60/#61 conservan sus autores y archivos; esta entrega se limita
al cliente Flutter y su documentación. La integración en main no se realiza aquí.

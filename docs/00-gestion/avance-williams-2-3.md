# Williams · preparación de Android 2.3

Se añade la plataforma Android al mismo proyecto Flutter, sobre el avance 2.2 del
PR #67 (`0ae86b59bb502ca025c9b0b4685ad4fe29a16fec`). La tarea completa depende de
1.7 y del despliegue HTTPS 1.8; el catálogo 2.1/2.2 sigue pendiente de contrato.

## Implementación

- Plantilla Kotlin/Gradle de Flutter 3.35.7, MainActivity e identidad provisional
  `pe.willakuy.piloto`; nombre WILLAKUY e icono vectorial acorde al cliente.
- INTERNET en el manifiesto principal y apertura de PDF HTTP(S) externa.
- Tráfico de API sin cifrar deshabilitado; debug permite solo desarrollo local.
- Validación de HTTPS en la configuración de Android release; web y desarrollo
  conservan sus orígenes locales para las pruebas existentes.
- Sin firma de distribución ni automatización de APK: corresponden a Jhonathan 2.4.
- [Guía de instalación y aceptación desde un teléfono](../../tecnologia/app/android/README.md).

## Verificación y límites

Entorno local: Flutter 3.35.7 / Dart 3.9.2. Análisis sin incidencias y **91 pruebas
Flutter aprobadas**, incluida la exigencia de HTTPS sin romper configuración web/local.
Se analizaron los diez XML y se contrastaron permiso de red, manifiesto, excepciones
locales debug, denegación HTTP general, MainActivity y ausencia de firma debug en release.
La compilación web release también pasó con el origen HTTP local de la regresión existente.
Estas verificaciones son estáticas; no sustituyen una compilación Gradle.

Se intentó `flutter build apk --debug --no-pub` con un origen HTTPS de ejemplo. La
herramienta se detuvo con `No Android SDK found`. El entorno no tiene Android SDK ni
un teléfono conectado: no se afirma compilación de APK, instalación, validación del
manifiesto fusionado ni aceptación Android. No se descargaron credenciales ni se
relajó TLS para intentar superar el bloqueo.

La guía detalla el ensayo por datos móviles: consulta citada, PDF original, retorno,
plazas por UGEL y fallo/recuperación de conexión. Falta ejecutar ese ensayo con la URL
real de 1.8 y un teléfono; registrar evidencia y revisión conjunta antes de cerrar 2.3.
No se modifica `tasks.md` ni se realiza merge a main.

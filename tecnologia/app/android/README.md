# Android · preparación de Williams 2.3

Plataforma generada con Flutter **3.35.7** sobre el cliente existente.
Nombre visible WILLAKUY; identidad provisional `pe.willakuy.piloto`. Confirmar esta
identidad con el equipo antes de distribuir. El icono vectorial usa el símbolo y
los colores del cliente; no requiere servicios externos.

## Preparar tu computadora

Instalar Android Studio y sus herramientas Android SDK. Con esta versión de Flutter,
la plantilla fija AGP 8.9.1, Kotlin 2.1.0 y Gradle 8.12. La extensión de Flutter
selecciona compile/target SDK 36, mínimo 24 y NDK 27.0.12077973. Usar el JDK compatible
con AGP (17 o superior compatible); comprobar la selección real con `flutter doctor -v`.
No cambiar estas versiones para ocultar un fallo de instalación.

Desde `tecnologia/app`:

```bash
flutter doctor -v
flutter doctor --android-licenses
flutter pub get --enforce-lockfile
flutter devices
```

`local.properties`, cachés, Gradle wrapper generado por Flutter, claves y archivos de
IDE se excluyen de Git. Usar los comandos Flutter, que preparan el wrapper cuando
hay SDK configurado. No hace falta ejecutar `flutter create` de nuevo.

## Ejecutar en teléfono o compilar para prueba

Activar depuración USB, conectar el teléfono y aceptar la autorización. Sustituir
`ID_DEL_TELEFONO` por el ID de `flutter devices` y el origen de ejemplo por la URL
HTTPS **real** publicada en 1.8 (sin ruta `/api`, sin tokens):

```bash
flutter run --debug -d ID_DEL_TELEFONO --dart-define=API_BASE_URL=https://api-piloto.example.org
flutter build apk --debug --dart-define=API_BASE_URL=https://api-piloto.example.org
```

`example.org` es un marcador de documentación, no un backend del proyecto. El APK
debug se genera en `build/app/outputs/flutter-apk/app-debug.apk` cuando la compilación
termine; no se entrega un APK en este PR. La firma de distribución pertenece a 2.4.
Release no toma automáticamente la clave de debug y no contiene claves privadas.

Android release exige HTTPS en `API_BASE_URL`. La configuración Android bloquea
HTTP general; en debug permite únicamente `10.0.2.2`, `127.0.0.1` y `localhost` para
emulador/`adb reverse`. Para desarrollo con emulador, usar
`--dart-define=API_BASE_URL=http://10.0.2.2:8000`. Esto no acredita el ensayo por datos
móviles. En el teléfono, localhost identifica al teléfono, no a tu laptop.

El permiso INTERNET está en el manifiesto principal. Los PDF se abren en una app
externa por HTTP(S), conservando la URL original de cada cita; el cliente no pide
permisos de almacenamiento ni credenciales de Mistral/Groq.

## Evidencia pendiente para cerrar 2.3

Con un despliegue HTTPS de 1.8 disponible y el APK instalado:

1. Desactivar Wi-Fi y cualquier `adb reverse`; usar datos móviles. Registrar modelo,
   versión de Android, commit del cliente, origen HTTPS y fecha. No publicar tokens.
2. Abrir WILLAKUY, enviar una pregunta del corpus de prueba y comprobar respuesta,
   cita, página y pasaje con el original.
3. Abrir el PDF desde la cita y registrar su URL exacta y la página esperada. Volver
   a la app y comprobar que se conserva la respuesta.
4. Abrir Plazas, filtrar por UGEL y comprobar detalle y fuente contra SQL.
5. Desactivar datos, observar error recuperable, restaurar conexión y reintentar la
   misma pregunta. Comprobar que no aparecen respuestas ni plazas inventadas.
6. Adjuntar capturas del teléfono y resultados por caso; registrar fallos separados
   de backend/proveedor, cliente, navegador del PDF y conectividad.

No sustituir esta evidencia por tests de widgets, capturas móviles del motor Flutter,
un emulador o una solicitud por Wi-Fi. Explorar conserva el bloqueo del contrato 2.1.

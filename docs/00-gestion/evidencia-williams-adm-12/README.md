# Evidencia ADM-12 de Williams

Datos sintéticos exclusivamente. No acredita Google real, backend ADM-06 ni almacenamiento privado.

- [Salida de las 182 pruebas](pruebas.txt): 17 suites, una prueba HTTP externa omitida, cero fallos.
- [Resultado y hashes de fuentes](resultado.json).
- [Ejecutor temporal de test_api](ejecutor-test-api.dart.txt).
- [Generación de capturas](capturas-motor.dart.txt).

La ejecución local utilizó el SDK oficial Flutter 3.35.7 / Dart 3.9.2 disponible,
su frontend y `flutter_tester`, conservando las aserciones. El ejecutor carga los
mismos 17 archivos `_test.dart`, ejecuta sus pruebas reales y respeta la omisión
HTTP existente. No reemplaza las pruebas por comprobaciones de existencia de archivos.

## Reproducción estándar

Desde `tecnologia/app`, con Flutter 3.35.7 instalado:

```sh
flutter pub get --enforce-lockfile
flutter analyze --no-pub
flutter test --no-pub --reporter expanded
flutter build web --no-pub --release --no-web-resources-cdn
```

El [workflow](../../../.github/workflows/williams-admin-documentos.yml) añade
la compilación separada del harness y el recorrido Chromium. Todavía no hay un
resultado aprobado de este workflow para ADM-12.

Para repetir el método local, copiar `ejecutor-test-api.dart.txt` a
`tecnologia/app/.dart_tool/adm12_native_runner.dart` y, desde la app, utilizar
`FLUTTER_SDK` como ruta de un SDK oficial ya instalado:

```sh
"$FLUTTER_SDK/bin/cache/dart-sdk/bin/dartaotruntime" \
  "$FLUTTER_SDK/bin/cache/artifacts/engine/linux-x64/frontend_server_aot.dart.snapshot" \
  --sdk-root="$FLUTTER_SDK/bin/cache/artifacts/engine/common/flutter_patched_sdk/" \
  --target=flutter --packages=.dart_tool/package_config.json --enable-asserts \
  --output-dill=.dart_tool/adm12_tests.dill .dart_tool/adm12_native_runner.dart
FLUTTER_TEST=true CI=true \
  "$FLUTTER_SDK/bin/cache/artifacts/engine/linux-x64/flutter_tester" \
  --non-interactive --enable-software-rendering --skia-deterministic-rendering \
  --use-test-fonts --disable-asset-fonts --enable-checked-mode \
  --flutter-assets-dir=build/unit_test_assets .dart_tool/adm12_tests.dill
```

Las dependencias de la app y los assets de pruebas deben estar preparados. El
camino estándar anterior es el recomendado para un clon nuevo. El ejecutor
temporal solo registra el método efectivamente usado en este runtime.

## Capturas reales del motor Flutter

Estas imágenes se renderizaron desde los widgets del cambio, con la fuente local
Roboto y repositorios sintéticos de pruebas. No son diseños generados ni capturas
de navegador. El documento y la cuenta son ficticios; el selector nativo de
archivos del navegador y la persistencia del servidor quedan por verificar.

### Documentos en escritorio

![Documentos en escritorio](documentos-1440.0.png)

### Formulario en escritorio

![Formulario en escritorio](formulario-1440.0.png)

### Documentos en móvil

![Documentos en móvil](documentos-390.0.png)

### Formulario en móvil

![Formulario en móvil](formulario-390.0.png)

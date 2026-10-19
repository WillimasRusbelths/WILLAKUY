import 'package:flutter_test/flutter_test.dart';
import 'package:willakuy_app/core/app_config.dart';

void main() {
  test('acepta origen local de desarrollo y HTTPS de despliegue', () {
    expect(AppConfig('http://127.0.0.1:8010').apiBaseUrl.port, 8010);
    expect(
      AppConfig('https://api.example.org/').apiBaseUrl.host,
      'api.example.org',
    );
  });

  test(
    'rechaza configuración ausente o URL con credenciales/rutas/parámetros',
    () {
      for (final value in [
        '',
        'invalid',
        'javascript:alert(1)',
        'https://user:secret@example.org',
        'https://example.org/api',
        'https://example.org?key=secret',
        'https://example.org#token',
      ]) {
        expect(() => AppConfig(value), throwsArgumentError, reason: value);
      }
    },
  );
}

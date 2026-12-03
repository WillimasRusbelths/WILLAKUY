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

  test('Android release exige HTTPS sin alterar desarrollo web/local', () {
    expect(
      () => AppConfig('http://10.0.2.2:8000', requireHttps: true),
      throwsArgumentError,
    );
    expect(
      () => AppConfig('http://api.example.org', requireHttps: true),
      throwsArgumentError,
    );
    expect(
      AppConfig(
        'https://api.example.org',
        requireHttps: true,
      ).apiBaseUrl.scheme,
      'https',
    );
    expect(AppConfig('http://10.0.2.2:8000').apiBaseUrl.host, '10.0.2.2');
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


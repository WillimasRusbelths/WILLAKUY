import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:willakuy_app/data/http_admin_repository.dart';
import 'package:willakuy_app/domain/admin_repository.dart';

const id = '11111111-1111-4111-8111-111111111111';
final csrf = 'a' * 64;
final nonce = 'b' * 64;
Map<String, Object> session() => {
  'administrador_id': id,
  'correo': 'admin@example.com',
  'csrf_token': csrf,
  'vence_en': '2030-01-01T12:00:00Z',
  'requiere_reautenticacion': false,
};
http.Response json(Object value, [int status = 200]) => http.Response(
  jsonEncode(value),
  status,
  headers: {'content-type': 'application/json'},
);
HttpAdminRepository repo(
  Future<http.Response> Function(http.Request) callback,
) => HttpAdminRepository(
  origin: Uri.parse('https://portal.example'),
  client: MockClient(callback),
);

void main() {
  test('sesión tipada usa exclusivamente la ruta administrativa', () async {
    final r = repo((q) async {
      expect(q.method, 'GET');
      expect(q.url.toString(), 'https://portal.example/api/v1/admin/sesion');
      expect(q.headers.containsKey('authorization'), false);
      expect(q.followRedirects, false);
      return json(session());
    });
    final s = await r.consultarSesion();
    expect(s.correo, 'admin@example.com');
    expect(s.csrf, csrf);
  });
  test('desafío y credencial usan nonce del SDK y CSRF del desafío', () async {
    final r = repo((q) async {
      if (q.method == 'GET') {
        return json({
          'desafio_id': id,
          'nonce': nonce,
          'csrf_token': csrf,
          'vence_en': '2030-01-01T12:00:00Z',
        });
      }
      expect(q.url.path, '/api/v1/admin/sesion/google');
      expect(q.headers['X-CSRF-Token'], csrf);
      expect(jsonDecode(q.body), {
        'credential': 'credencial-sintetica',
        'desafio_id': id,
      });
      expect(q.body.contains(nonce), false);
      return json(session());
    });
    final d = await r.emitirDesafio();
    expect(d.nonce, nonce);
    expect((await r.ingresar('credencial-sintetica', d)).id, id);
  });
  test('cierre lleva CSRF de sesión y acepta sesión ya vencida', () async {
    for (final status in [204, 401]) {
      await repo((q) async {
        expect(q.method, 'POST');
        expect(q.url.path, '/api/v1/admin/sesion/cerrar');
        expect(q.headers['X-CSRF-Token'], csrf);
        expect(q.body, '');
        return http.Response('', status);
      }).cerrarSesion(csrf);
    }
  });
  test(
    'preserva 401/403/429/503 y código seguro sin reflejar cuerpo',
    () async {
      for (final status in [401, 403, 429, 503]) {
        expect(
          repo(
            (_) async => json({
              'codigo': 'acceso_denegado',
              'id_solicitud': 'r-1',
              'detalle': 'contenido privado',
            }, status),
          ).consultarSesion(),
          throwsA(
            isA<AdminFailure>()
                .having((e) => e.status, 'status', status)
                .having((e) => e.solicitud, 'solicitud', 'r-1'),
          ),
        );
      }
    },
  );
  test('rechaza HTML del proxy, JSON inválido y campos incoherentes', () async {
    final responses = [
      http.Response('<html>SPA</html>', 200),
      http.Response('{', 200, headers: {'content-type': 'application/json'}),
      json({...session(), 'administrador_id': 'inventado'}),
      json({...session(), 'csrf_token': 'corto'}),
      json({...session(), 'requiere_reautenticacion': 'false'}),
      json({...session(), 'vence_en': 'sin-fecha'}),
    ];
    for (final response in responses) {
      await expectLater(
        repo((_) async => response).consultarSesion(),
        throwsA(isA<AdminFailure>()),
      );
    }
  });
  test('no acepta redirección ni respuesta ilimitada', () async {
    for (final response in [
      http.Response('', 302, headers: {'location': 'https://otro.example'}),
      http.Response('x' * 65537, 200),
    ]) {
      await expectLater(
        repo((_) async => response).consultarSesion(),
        throwsA(isA<AdminFailure>()),
      );
    }
  });
  test('conexión fallida es recuperable', () async {
    await expectLater(
      repo(
        (_) async => throw http.ClientException('detalle privado'),
      ).consultarSesion(),
      throwsA(
        isA<AdminFailure>().having(
          (e) => e.codigo,
          'codigo',
          'conexion_no_disponible',
        ),
      ),
    );
  });
  test('configuración rechaza rutas, credenciales y orígenes no HTTP', () {
    for (final value in [
      'https://x.example/path',
      'https://user:pass@x.example',
      'file:///tmp/x',
      'https://x.example?x=1',
    ]) {
      expect(
        () => HttpAdminRepository(
          origin: Uri.parse(value),
          client: MockClient((_) async => json(session())),
        ),
        throwsArgumentError,
      );
    }
  });
}

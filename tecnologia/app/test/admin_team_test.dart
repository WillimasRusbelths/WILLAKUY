import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:willakuy_app/data/http_admin_repository.dart';
import 'package:willakuy_app/presentation/admin/admin_access_controller.dart';
import 'package:willakuy_app/presentation/admin/admin_team_panel.dart';

const actor = '295c93d8-c272-48fe-9abc-138c8d27f7cb';
const other = '295c93d8-c272-48fe-9abc-138c8d27f7cc';
const challenge = '295c93d8-c272-48fe-9abc-138c8d27f7cd';
const date = '2026-12-02T14:00:00Z';
final oldCsrf = 'a' * 64, newCsrf = 'b' * 64, challengeCsrf = 'c' * 64;

http.Response jsonResult(Object body, [int status = 200]) => http.Response(
  jsonEncode(body),
  status,
  headers: {'content-type': 'application/json; charset=utf-8'},
);

Map<String, Object> session(String csrf, {bool stale = false}) => {
  'administrador_id': actor,
  'correo': 'primera@example.org',
  'csrf_token': csrf,
  'vence_en': DateTime.now().toUtc().add(const Duration(hours: 1)).toIso8601String(),
  'requiere_reautenticacion': stale,
};

Map<String, Object> account(String id, String email, {bool active = true}) => {
  'estado': active ? 'activo' : 'pendiente',
  if (active)
    'administrador': {'id': id, 'correo': email, 'vinculado_en': date}
  else
    'autorizacion': {'id': id, 'correo': email, 'autorizado_en': date},
};

Map<String, Object> page(List<Object> items, {int number = 1, int? total}) => {
  'pagina': number, 'tamano': 20, 'total': total ?? items.length, 'items': items,
};

HttpAdminRepository repository(
  Future<http.Response> Function(http.Request) respond,
) => HttpAdminRepository(
  origin: Uri.parse('https://portal.example.org'), client: MockClient(respond),
);

Future<void> render(
  WidgetTester tester,
  HttpAdminRepository repository, {
  bool history = false,
}) async {
  final access = AdminAccessController(
    repository, clientId: 'prueba.apps.googleusercontent.com',
  );
  await access.prepare();
  await tester.pumpWidget(MaterialApp(
    home: _SessionFixture(access: access, repository: repository, history: history),
  ));
  await tester.pumpAndSettle();
}

class _SessionFixture extends StatefulWidget {
  const _SessionFixture({
    required this.access,
    required this.repository,
    required this.history,
  });

  final AdminAccessController access;
  final HttpAdminRepository repository;
  final bool history;

  @override
  State<_SessionFixture> createState() => _SessionFixtureState();
}

class _SessionFixtureState extends State<_SessionFixture> {
  @override
  void dispose() {
    widget.access.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SingleChildScrollView(
      child: ListenableBuilder(
        listenable: widget.access,
        builder: (_, _) => AdminTeamPanel(
          access: widget.access,
          repository: widget.repository,
          history: widget.history,
          googleButton: ({
            required clientId,
            required nonce,
            required onCredential,
            required onError,
          }) => TextButton(
            onPressed: () => onCredential('credencial-sintetica'),
            child: const Text('Google de prueba'),
          ),
        ),
      ),
    ),
  );
}

Future<void> tapText(WidgetTester tester, String text) async {
  final button = find.text(text);
  await tester.ensureVisible(button);
  await tester.tap(button);
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('Google rota CSRF y requiere confirmación antes de autorizar', (tester) async {
    var writes = 0;
    final reply = Completer<http.Response>();
    final admin = repository((request) async {
      switch (request.url.path) {
        case '/api/v1/admin/sesion':
          return jsonResult(session(oldCsrf, stale: true));
        case '/api/v1/admin/sesion/desafio':
          return jsonResult({
            'desafio_id': challenge,
            'nonce': 'd' * 64,
            'csrf_token': challengeCsrf,
            'vence_en': DateTime.now().toUtc().add(const Duration(minutes: 5)).toIso8601String(),
          });
        case '/api/v1/admin/sesion/reauth':
          expect(request.headers['X-CSRF-Token'], challengeCsrf);
          expect(jsonDecode(request.body), {
            'credential': 'credencial-sintetica', 'desafio_id': challenge,
          });
          return jsonResult(session(newCsrf));
        case '/api/v1/admin/administradores':
          return jsonResult(page([account(actor, 'primera@example.org')]));
        case '/api/v1/admin/administradores/autorizaciones':
          writes++;
          expect(request.headers['X-CSRF-Token'], newCsrf);
          expect(jsonDecode(request.body), {'correo': 'segunda@example.org', 'confirmar': true});
          return reply.future;
      }
      throw StateError('Ruta inesperada: ${request.url.path}');
    });
    await render(tester, admin);
    await tapText(tester, 'Autorizar administrador');
    await tester.enterText(find.byType(TextFormField), 'segunda@example.org');
    await tapText(tester, 'Verificar con Google');
    await tapText(tester, 'Google de prueba');
    expect(writes, 0);
    final confirm = find.text('Confirmar cambio');
    await tester.ensureVisible(confirm);
    await tester.tap(confirm);
    await tester.tap(confirm);
    await tester.pump();
    expect(writes, 1);
    reply.complete(jsonResult({'id': other}, 201));
    await tester.pumpAndSettle();
    expect(find.textContaining('Autorización registrada'), findsOneWidget);
  });

  testWidgets('el último activo está protegido y una autorización se cancela explícitamente', (tester) async {
    var deletes = 0;
    final admin = repository((request) async {
      switch (request.url.path) {
        case '/api/v1/admin/sesion':
          return jsonResult(session(oldCsrf));
        case '/api/v1/admin/administradores':
          return jsonResult(page([
            account(actor, 'primera@example.org'),
            if (deletes == 0) account(other, 'segunda@example.org', active: false),
          ]));
        case '/api/v1/admin/administradores/autorizaciones/$other':
          expect(request.method, 'DELETE');
          expect(request.headers['X-Confirmar'], 'true');
          expect(request.headers['X-CSRF-Token'], oldCsrf);
          deletes++;
          return http.Response('', 204);
      }
      throw StateError('Ruta inesperada: ${request.url.path}');
    });
    await render(tester, admin);
    final revoke = tester.widget<IconButton>(find.byWidgetPredicate(
      (widget) => widget is IconButton && widget.tooltip == 'Revocar acceso',
    ));
    expect(revoke.onPressed, isNull);
    await tester.tap(find.byTooltip('Cancelar autorización'));
    await tester.pumpAndSettle();
    expect(deletes, 0);
    await tapText(tester, 'Confirmar cambio');
    expect(deletes, 1);
    expect(find.text('segunda@example.org'), findsNothing);
  });

  testWidgets('revocar exige motivo y respeta el rechazo del servidor', (tester) async {
    var posts = 0;
    final admin = repository((request) async {
      switch (request.url.path) {
        case '/api/v1/admin/sesion':
          return jsonResult(session(oldCsrf));
        case '/api/v1/admin/administradores':
          return jsonResult(page([
            account(actor, 'primera@example.org'), account(other, 'segunda@example.org'),
          ]));
        case '/api/v1/admin/administradores/$other/revocacion':
          posts++;
          expect(jsonDecode(request.body), {'motivo': 'Cambio de encargado', 'confirmar': true});
          return jsonResult({'codigo': 'ultimo_administrador'}, 409);
      }
      throw StateError('Ruta inesperada: ${request.url.path}');
    });
    await render(tester, admin);
    await tester.tap(find.byTooltip('Revocar acceso').last);
    await tester.pumpAndSettle();
    await tapText(tester, 'Confirmar cambio');
    expect(posts, 0);
    await tester.enterText(find.byType(TextFormField), 'Cambio de encargado');
    await tapText(tester, 'Confirmar cambio');
    expect(posts, 1);
    expect(find.text('Debe quedar al menos un administrador activo.'), findsOneWidget);
  });

  testWidgets('historial filtra, pagina y elimina los datos si vence la sesión', (tester) async {
    final queries = <Map<String, String>>[];
    final admin = repository((request) async {
      if (request.url.path == '/api/v1/admin/sesion') return jsonResult(session(oldCsrf));
      expect(request.url.path, '/api/v1/admin/historial');
      queries.add(request.url.queryParameters);
      if (request.url.queryParameters['pagina'] == '2') {
        return jsonResult({'codigo': 'sesion_vencida'}, 401);
      }
      return jsonResult(page([
        {'id': other, 'actor_id': actor, 'accion': 'admin_revocado', 'recurso_id': other,
          'ocurrido_en': date, 'resultado': 'confirmado', 'motivo': 'Dato de prueba'},
      ], total: 21));
    });
    await tester.binding.setSurfaceSize(const Size(390, 844));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    await render(tester, admin, history: true);
    await tester.enterText(find.byType(TextFormField).first, 'admin_revocado');
    await tapText(tester, 'Filtrar historial');
    expect(queries.last, {'pagina': '1', 'accion': 'admin_revocado'});
    expect(find.textContaining('Dato de prueba'), findsOneWidget);
    await tapText(tester, 'Siguiente');
    expect(queries.last, {'pagina': '2', 'accion': 'admin_revocado'});
    expect(find.textContaining('Dato de prueba'), findsNothing);
    expect(find.text('Historial'), findsNothing);
  });
}

import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:willakuy_app/app.dart';
import 'package:willakuy_app/domain/admin_repository.dart';
import 'package:willakuy_app/presentation/admin/admin_access_controller.dart';
import 'package:willakuy_app/presentation/admin/admin_access_view.dart';
import 'package:willakuy_app/presentation/admin/admin_brand_access.dart';
import 'fixtures.dart';

const googleId = '123-test.apps.googleusercontent.com';

class FakeAdmin implements AdminRepository {
  int challenges = 0, logins = 0, reads = 0, closes = 0;
  AdminFailure? failure;
  AdminSession? current;
  Completer<AdminSession>? pending;
  bool failClose = false;
  final challenge = AdminChallenge(
    id: 'd',
    nonce: 'nonce',
    csrf: 'csrf-desafio',
    vence: DateTime.now().toUtc().add(const Duration(minutes: 5)),
  );
  AdminSession makeSession() => AdminSession(
    id: 'admin',
    correo: 'encargado@example.com',
    csrf: 'csrf-sesion',
    vence: DateTime.now().toUtc().add(const Duration(minutes: 30)),
    reautenticar: false,
  );
  @override
  Future<AdminSession> consultarSesion() async {
    reads++;
    if (current != null) return current!;
    throw const AdminFailure('sesion_requerida', status: 401);
  }

  @override
  Future<AdminChallenge> emitirDesafio() async {
    challenges++;
    return challenge;
  }

  @override
  Future<AdminSession> ingresar(String credential, AdminChallenge d) async {
    logins++;
    if (failure != null) throw failure!;
    return pending?.future ?? (current = makeSession());
  }

  @override
  Future<void> cerrarSesion(String csrf) async {
    closes++;
    expect(csrf, 'csrf-sesion');
    if (failClose) throw const AdminFailure('conexion_no_disponible');
    current = null;
  }
}

Widget googleTestButton({
  required String clientId,
  required String nonce,
  required ValueChanged<String> onCredential,
  required VoidCallback onError,
}) => OutlinedButton(
  onPressed: () => onCredential('solo-prueba'),
  child: const Text('Continuar con Google'),
);

void main() {
  testWidgets('logo mantiene su nodo accesible separado de Consultar', (
    t,
  ) async {
    t.view.physicalSize = const Size(1440, 1000);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.resetPhysicalSize);
    addTearDown(t.view.resetDevicePixelRatio);
    final handle = t.ensureSemantics();
    try {
      await t.pumpWidget(
        WillakuyApp(
          repository: FakeRepository(),
          administracion: FakeAdmin(),
          googleClientId: googleId,
          googleButton: googleTestButton,
        ),
      );
      await t.pumpAndSettle();
      final logo = find.byWidgetPredicate(
        (w) =>
            w is Semantics && w.properties.identifier == 'willakuy-admin-logo',
      );
      expect(logo, findsOneWidget);
      expect(
        t.getSemantics(logo).getSemanticsData().label,
        'WILLAKUY. Acceso del personal con Enter.',
      );
    } finally {
      handle.dispose();
    }
  });
  testWidgets('logo espera exactamente dos segundos y abre una sola vez', (
    t,
  ) async {
    var calls = 0;
    await t.pumpWidget(
      MaterialApp(
        home: Center(
          child: AdminBrandAccess(
            onOpen: () => calls++,
            child: const Text('Logo'),
          ),
        ),
      ),
    );
    final g = await t.startGesture(t.getCenter(find.text('Logo')));
    await t.pump(const Duration(milliseconds: 1999));
    expect(calls, 0);
    await t.pump(const Duration(milliseconds: 1));
    expect(calls, 1);
    await t.pump(const Duration(seconds: 3));
    expect(calls, 1);
    await g.up();
  });
  testWidgets('clic corto, arrastre y cancelación no abren', (t) async {
    var calls = 0, taps = 0;
    await t.pumpWidget(
      MaterialApp(
        home: Center(
          child: AdminBrandAccess(
            onOpen: () => calls++,
            onTap: () => taps++,
            child: const SizedBox(width: 100, height: 50),
          ),
        ),
      ),
    );
    final target = find.byType(AdminBrandAccess);
    await t.tap(target);
    await t.pump(const Duration(seconds: 3));
    expect(calls, 0);
    expect(taps, 1);
    var g = await t.startGesture(t.getCenter(target));
    await g.moveBy(const Offset(15, 0));
    await t.pump(const Duration(seconds: 3));
    await g.up();
    expect(calls, 0);
    expect(taps, 1);
    g = await t.startGesture(t.getCenter(target));
    await g.cancel();
    await t.pump(const Duration(seconds: 3));
    expect(calls, 0);
  });
  testWidgets('Enter abre sin gesto', (t) async {
    var calls = 0;
    final focus = FocusNode();
    addTearDown(focus.dispose);
    await t.pumpWidget(
      MaterialApp(
        home: AdminBrandAccess(
          focusNode: focus,
          onOpen: () => calls++,
          child: const Text('Logo'),
        ),
      ),
    );
    focus.requestFocus();
    await t.pump();
    await t.sendKeyEvent(LogicalKeyboardKey.enter);
    expect(calls, 1);
  });
  test('cuenta no autorizada no crea sesión y permite nuevo desafío', () async {
    final r = FakeAdmin()
      ..failure = const AdminFailure('acceso_denegado', status: 403);
    final c = AdminAccessController(r, clientId: googleId);
    addTearDown(c.dispose);
    await c.prepare();
    expect(c.state, AdminAccessState.ready);
    await c.signIn('token');
    expect(c.state, AdminAccessState.denied);
    expect(c.session, isNull);
    await c.prepare();
    expect(r.challenges, 2);
    expect(c.state, AdminAccessState.ready);
  });
  test(
    'doble callback y resultado después de cancelar no abren sesión',
    () async {
      final r = FakeAdmin()..pending = Completer<AdminSession>();
      final c = AdminAccessController(r, clientId: googleId);
      addTearDown(c.dispose);
      await c.prepare();
      final pending = c.signIn('token');
      await c.signIn('otro');
      expect(r.logins, 1);
      c.cancelAttempt();
      r.pending!.complete(r.makeSession());
      await pending;
      expect(c.session, isNull);
    },
  );
  test('sin client ID explica configuración sin pedir un token', () async {
    final r = FakeAdmin();
    final c = AdminAccessController(r, clientId: '');
    addTearDown(c.dispose);
    await c.prepare();
    expect(c.state, AdminAccessState.notConfigured);
    expect(r.challenges, 0);
  });
  test(
    'sesión existente se restaura y fallo de cierre no inventa éxito',
    () async {
      final r = FakeAdmin();
      r.current = r.makeSession();
      final c = AdminAccessController(r, clientId: googleId);
      addTearDown(c.dispose);
      await c.prepare();
      expect(c.state, AdminAccessState.authorized);
      expect(r.challenges, 0);
      r.failClose = true;
      expect(await c.logout(), false);
      expect(c.session, isNotNull);
      r.failClose = false;
      expect(await c.logout(), true);
      expect(c.session, isNull);
    },
  );
  testWidgets('modal centrado, Escape y foco restaurado al logo', (t) async {
    final r = FakeAdmin();
    await t.pumpWidget(
      WillakuyApp(
        repository: FakeRepository(),
        administracion: r,
        googleClientId: googleId,
        googleButton: googleTestButton,
      ),
    );
    final g = await t.startGesture(t.getCenter(find.byType(AdminBrandAccess)));
    await t.pump(const Duration(seconds: 2));
    await g.up();
    await t.pumpAndSettle();
    expect(find.text('Acceso administrativo'), findsOneWidget);
    expect(find.text('Continuar con Google'), findsOneWidget);
    expect(
      find.byType(TextField),
      findsOneWidget,
    ); // Solo el buscador del portal detrás.
    expect(t.getCenter(find.byType(Dialog)).dx, closeTo(400, 2));
    await t.sendKeyEvent(LogicalKeyboardKey.escape);
    await t.pumpAndSettle();
    expect(find.byType(Dialog), findsNothing);
    await t.sendKeyEvent(LogicalKeyboardKey.enter);
    await t.pumpAndSettle();
    expect(find.byType(Dialog), findsOneWidget);
    await t.tap(find.byTooltip('Cerrar acceso administrativo'));
    await t.pumpAndSettle();
  });
  testWidgets('/admin restaura acceso y cierra sesión sin afectar portal', (
    t,
  ) async {
    final r = FakeAdmin();
    r.current = r.makeSession();
    await t.pumpWidget(
      WillakuyApp(
        repository: FakeRepository(),
        administracion: r,
        googleClientId: googleId,
        googleButton: googleTestButton,
        initialRoute: '/admin',
      ),
    );
    await t.pumpAndSettle();
    expect(find.text('Sesión administrativa activa'), findsOneWidget);
    await t.tap(find.text('Cerrar sesión'));
    await t.pumpAndSettle();
    expect(r.closes, 1);
    expect(find.text('Sesión administrativa activa'), findsNothing);
  });
  testWidgets('acceso adaptable a 320 px y escala 1.6 sin overflow', (t) async {
    t.view.resetPhysicalSize();
    t.view.physicalSize = const Size(320, 800);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.resetPhysicalSize);
    addTearDown(t.view.resetDevicePixelRatio);
    final c = AdminAccessController(FakeAdmin(), clientId: googleId);
    addTearDown(c.dispose);
    await t.pumpWidget(
      MaterialApp(
        home: MediaQuery(
          data: const MediaQueryData(textScaler: TextScaler.linear(1.6)),
          child: Scaffold(
            body: Center(
              child: SizedBox(
                width: 300,
                child: AdminAccessView(
                  controller: c,
                  googleButton: googleTestButton,
                  onClose: () {},
                  onAuthorized: () {},
                ),
              ),
            ),
          ),
        ),
      ),
    );
    await t.pumpAndSettle();
    expect(t.takeException(), isNull);
  });
  testWidgets('login denegado, cambio de cuenta e ingreso confirmado', (
    t,
  ) async {
    final r = FakeAdmin()
      ..failure = const AdminFailure('acceso_denegado', status: 403);
    await t.pumpWidget(
      WillakuyApp(
        repository: FakeRepository(),
        administracion: r,
        googleClientId: googleId,
        googleButton: googleTestButton,
        initialRoute: '/admin',
      ),
    );
    await t.pumpAndSettle();
    await t.tap(find.text('Continuar con Google'));
    await t.pumpAndSettle();
    expect(find.textContaining('Tu cuenta no tiene acceso'), findsOneWidget);
    expect(find.text('Sesión administrativa activa'), findsNothing);
    r.failure = null;
    await t.tap(find.text('Usar otra cuenta'));
    await t.pumpAndSettle();
    await t.tap(find.text('Continuar con Google'));
    await t.pumpAndSettle();
    expect(find.text('Sesión administrativa activa'), findsOneWidget);
    expect(r.challenges, 2);
    expect(r.logins, 2);
  });
  test(
    'sesión vencida se distingue y solo renueva con acción explícita',
    () async {
      final r = ExpiredAdmin();
      final c = AdminAccessController(r, clientId: googleId);
      addTearDown(c.dispose);
      await c.prepare();
      expect(c.state, AdminAccessState.expired);
      expect(r.challenges, 0);
      await c.prepare(renew: true);
      expect(c.state, AdminAccessState.ready);
      expect(r.challenges, 1);
    },
  );
  testWidgets('vencimiento elimina identidad y evita acceso privado', (
    t,
  ) async {
    final r = FakeAdmin();
    r.current = AdminSession(
      id: 'a',
      correo: 'encargado@example.com',
      csrf: 'csrf-sesion',
      vence: DateTime.now().toUtc().add(const Duration(seconds: 3)),
      reautenticar: false,
    );
    final c = AdminAccessController(r, clientId: googleId);
    addTearDown(c.dispose);
    await c.prepare();
    expect(c.session, isNotNull);
    await t.pump(const Duration(seconds: 4));
    expect(c.session, isNull);
    expect(c.state, AdminAccessState.expired);
  });
}

class ExpiredAdmin extends FakeAdmin {
  @override
  Future<AdminSession> consultarSesion() async {
    throw const AdminFailure('sesion_vencida', status: 401);
  }
}

import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:willakuy_app/app.dart';
import 'package:willakuy_app/domain/consulta_repository.dart';
import 'package:willakuy_app/domain/seguimientos_repository.dart';
import 'package:willakuy_app/presentation/seguimientos_controller.dart';
import 'catalogo_fixtures.dart';
import 'fixtures.dart';

class SeguimientosPrueba implements SeguimientosRepository {
  final items = <Seguimiento>[];
  int consultas = 0, altas = 0, bajas = 0, lecturas = 0, pagina = 1;
  bool fallo = false, leido = false;
  Completer<Seguimiento>? altaPendiente;
  Aviso aviso() => Aviso(
    id: 1,
    motivo: 'nueva_version',
    publicacion: publicacionPrueba('cronograma'),
    version: 'a' * 64,
    creadoEn: DateTime.utc(2026, 11, 28),
    leidoEn: leido ? DateTime.utc(2026, 11, 29) : null,
  );
  @override
  Future<List<Seguimiento>> listar() async {
    if (fallo) throw const ConsultaFailure('Sin conexión de prueba.');
    return List.of(items);
  }

  @override
  Future<PaginaAvisos> avisos(int p) async {
    consultas++;
    if (fallo) throw const ConsultaFailure('Sin conexión de prueba.');
    pagina = p;
    return PaginaAvisos(
      items: [aviso()],
      pagina: p,
      total: 21,
      pendientes: leido ? 0 : 1,
    );
  }

  @override
  Future<Seguimiento> seguir(String id, AlcanceSeguimiento a) async {
    altas++;
    if (fallo) throw const ConsultaFailure('Sin conexión de prueba.');
    final s = altaPendiente != null
        ? await altaPendiente!.future
        : Seguimiento(
            alcance: a,
            publicacion: publicacionPrueba(id),
            creadoEn: DateTime.utc(2026),
          );
    items.removeWhere((s) => s.publicacion.id == id && s.alcance == a);
    items.add(s);
    return s;
  }

  @override
  Future<void> dejarDeSeguir(String id, AlcanceSeguimiento a) async {
    bajas++;
    if (fallo) throw const ConsultaFailure('Sin conexión de prueba.');
    items.removeWhere((s) => s.publicacion.id == id && s.alcance == a);
  }

  @override
  Future<Aviso> leer(int id) async {
    lecturas++;
    if (fallo) throw const ConsultaFailure('Sin conexión de prueba.');
    leido = true;
    return aviso();
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  test(
    'el controller conserva datos y reintenta exactamente la baja fallida',
    () async {
      final r = SeguimientosPrueba();
      final c = SeguimientosController(r);
      addTearDown(c.dispose);
      await c.actualizar();
      await c.cambiar('cronograma', AlcanceSeguimiento.documento, true);
      r.fallo = true;
      await c.cambiar('cronograma', AlcanceSeguimiento.documento, false);
      expect(c.seguimientos, hasLength(1));
      expect(c.error, isNotNull);
      r.fallo = false;
      await c.reintentar();
      expect(c.seguimientos, isEmpty);
      expect(r.bajas, 2);
    },
  );
  test(
    'lectura fallida conserva pendiente y su reintento lo descuenta una sola vez',
    () async {
      final r = SeguimientosPrueba();
      final c = SeguimientosController(r);
      addTearDown(c.dispose);
      await c.actualizar();
      final aviso = c.paginaAvisos!.items.single;
      r.fallo = true;
      await c.leer(aviso);
      expect(c.pendientes, 1);
      r.fallo = false;
      await c.reintentar();
      expect(c.pendientes, 0);
      expect(c.paginaAvisos!.items.single.pendiente, false);
    },
  );
  test('dispose ignora respuestas tardías', () async {
    final r = SeguimientosPrueba()..altaPendiente = Completer<Seguimiento>();
    final c = SeguimientosController(r);
    final f = c.cambiar('cronograma', AlcanceSeguimiento.documento, true);
    c.dispose();
    r.altaPendiente!.complete(
      Seguimiento(
        alcance: AlcanceSeguimiento.documento,
        publicacion: publicacionPrueba('cronograma'),
        creadoEn: DateTime.utc(2026),
      ),
    );
    await f;
  });
  Future<void> abrir(
    WidgetTester t,
    SeguimientosPrueba r, {
    double width = 390,
  }) async {
    t.view.physicalSize = Size(width, 844);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.resetPhysicalSize);
    addTearDown(t.view.resetDevicePixelRatio);
    await t.pumpWidget(
      WillakuyApp(
        repository: FakeRepository(),
        catalogo: CatalogoPrueba(),
        seguimientos: r,
      ),
    );
    await t.pumpAndSettle();
  }

  testWidgets(
    'Seguimientos abre, muestra vacío, la campana abre y persiste lectura al regresar',
    (t) async {
      final r = SeguimientosPrueba();
      await abrir(t, r);
      await t.tap(find.text('Seguimientos'));
      await t.pumpAndSettle();
      expect(find.text('Mis seguimientos'), findsOneWidget);
      expect(find.textContaining('Todavía no sigues'), findsOneWidget);
      await t.tap(find.byTooltip('Avisos · 1 pendientes'));
      await t.pumpAndSettle();
      await t.tap(find.text('Marcar como leído'));
      await t.pumpAndSettle();
      expect(find.text('Nueva versión · Leído'), findsOneWidget);
      await t.tap(find.byType(BackButton));
      await t.pumpAndSettle();
      expect(find.byTooltip('Avisos · 0 pendientes'), findsOneWidget);
      final prev = r.consultas;
      t.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
      t.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
      await t.pumpAndSettle();
      expect(r.consultas, prev + 1);
      expect(r.leido, true);
      expect(t.takeException(), isNull);
    },
  );
  testWidgets(
    'ficha permite seguir ambos alcances y navegar desde Mis seguimientos',
    (t) async {
      final r = SeguimientosPrueba();
      await abrir(t, r, width: 1440);
      await t.tap(find.text('Explorar'));
      await t.pumpAndSettle();
      await t.tap(find.text('Ver publicación'));
      await t.pumpAndSettle();
      for (final text in [
        'Este documento',
        'Esta convocatoria y sus publicaciones',
      ]) {
        final control = find.widgetWithText(SwitchListTile, text);
        await t.ensureVisible(control);
        await t.tap(control);
        await t.pumpAndSettle();
      }
      expect(r.altas, 2);
      await t.tap(find.byType(BackButton));
      await t.pumpAndSettle();
      await t.tap(find.text('Seguimientos'));
      await t.pumpAndSettle();
      expect(find.text('Dejar de seguir'), findsNWidgets(2));
      await t.tap(find.text('Ver publicación').first);
      await t.pumpAndSettle();
      expect(find.text('Publicaciones relacionadas'), findsOneWidget);
      expect(t.takeException(), isNull);
    },
  );
  testWidgets(
    'un fallo al volver a primer plano conserva los avisos y permite reintentar',
    (t) async {
      final r = SeguimientosPrueba();
      await abrir(t, r);
      await t.tap(find.byTooltip('Avisos · 1 pendientes'));
      await t.pumpAndSettle();
      r.fallo = true;
      t.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
      t.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
      await t.pumpAndSettle();
      expect(find.text('Cronograma DEMO-001'), findsOneWidget);
      expect(find.text('Sin conexión de prueba.'), findsOneWidget);
      r.fallo = false;
      await t.tap(find.text('Reintentar'));
      await t.pumpAndSettle();
      expect(find.text('Sin conexión de prueba.'), findsNothing);
      await t.tap(find.text('Siguiente'));
      await t.pumpAndSettle();
      expect(r.pagina, 2);
      expect(find.text('Página 2'), findsOneWidget);
    },
  );
  testWidgets(
    'SafeArea mantiene el compositor sobre la navegación Android y el teclado',
    (t) async {
      final r = SeguimientosPrueba();
      await abrir(t, r);
      t.view.padding = FakeViewPadding(bottom: 34);
      t.view.viewPadding = FakeViewPadding(bottom: 34);
      addTearDown(t.view.resetPadding);
      addTearDown(t.view.resetViewPadding);
      await t.pumpAndSettle();
      await t.enterText(find.byType(TextFormField), 'consulta sintética');
      await t.tap(find.byKey(const ValueKey('enviar-consulta')));
      await t.pumpAndSettle();
      final send = find.byKey(const ValueKey('enviar-consulta'));
      expect(t.getBottomRight(send).dy, lessThanOrEqualTo(844 - 34));
      t.view.viewInsets = FakeViewPadding(bottom: 300);
      addTearDown(t.view.resetViewInsets);
      t.view.padding = FakeViewPadding.zero;
      await t.pumpAndSettle();
      expect(t.getBottomRight(send).dy, lessThanOrEqualTo(844 - 300));
      expect(t.takeException(), isNull);
    },
  );
}

import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:willakuy_app/app.dart';
import 'package:willakuy_app/domain/catalogo_repository.dart';
import 'package:willakuy_app/domain/consulta_repository.dart';
import 'package:willakuy_app/domain/respuesta_documental.dart';
import 'catalogo_fixtures.dart';
import 'fixtures.dart';

Future<void> abrirCatalogo(
  WidgetTester t,
  CatalogoRepository repo, {
  double width = 1440,
  double scale = 1,
}) async {
  t.view.devicePixelRatio = 1;
  t.view.physicalSize = Size(width, 1200);
  addTearDown(t.view.resetPhysicalSize);
  addTearDown(t.view.resetDevicePixelRatio);
  await t.pumpWidget(WillakuyApp(repository: FakeRepository(), catalogo: repo));
  if (scale != 1) {
    final context = t.element(find.byType(Scaffold).first);
    await t.pumpWidget(
      MediaQuery(
        data: MediaQuery.of(
          context,
        ).copyWith(textScaler: TextScaler.linear(scale)),
        child: WillakuyApp(repository: FakeRepository(), catalogo: repo),
      ),
    );
  }
  await t.pumpAndSettle();
  await t.tap(find.text('Explorar'));
  await t.pumpAndSettle();
}

Future<void> tocar(WidgetTester t, String label) async {
  await t.ensureVisible(find.text(label).last);
  await t.pumpAndSettle();
  await t.tap(find.text(label).last);
  await t.pumpAndSettle();
}

void main() {
  for (final width in [320.0, 390.0, 1440.0]) {
    testWidgets(
      'Explorar y ficha adaptables a $width, relacionadas y retorno',
      (t) async {
        final repo = CatalogoPrueba();
        await abrirCatalogo(t, repo, width: width);
        expect(find.text('2 publicaciones encontradas'), findsOneWidget);
        await t.enterText(find.byType(TextField).last, 'borrador conservado');
        await tocar(t, 'Ver publicación');
        expect(find.text('Publicaciones relacionadas'), findsOneWidget);
        await tocar(t, 'Fe de erratas DEMO-002');
        expect(repo.ids, ['cronograma', 'correccion']);
        expect(find.text('No hay publicaciones relacionadas.'), findsOneWidget);
        await t.tap(find.byType(BackButton).last);
        await t.pumpAndSettle();
        await t.tap(find.byType(BackButton).last);
        await t.pumpAndSettle();
        expect(find.text('Explora las publicaciones.'), findsOneWidget);
        expect(
          repo.filtros.length,
          2,
        ); // Portada y Explorar cargan sus listados una vez.
        expect(
          t.widget<TextField>(find.byType(TextField).last).controller!.text,
          'borrador conservado',
        );
        expect(t.takeException(), isNull);
      },
    );
  }
  testWidgets(
    'filtros, paginación y reintento conservan la consulta aplicada',
    (t) async {
      final repo = CatalogoPrueba();
      await abrirCatalogo(t, repo);
      await t.enterText(find.byType(TextField).last, 'resolución 014');
      await t.tap(find.byKey(const ValueKey('tipo-0')));
      await t.pumpAndSettle();
      await tocar(t, 'Resolución');
      await t.tap(find.byKey(const ValueKey('anio-0')));
      await t.pumpAndSettle();
      await tocar(t, '2027');
      await t.tap(find.byKey(const ValueKey('ugel-0')));
      await t.pumpAndSettle();
      await tocar(t, 'UGEL-DEMO-B');
      await tocar(t, 'Aplicar filtros');
      final q = repo.filtros.last;
      expect(
        (q.texto, q.tipo, q.anio, q.ugel, q.pagina),
        ('resolución 014', 'Resolución', 2027, 'UGEL-DEMO-B', 1),
      );
      await t.enterText(find.byType(TextField).last, 'borrador sin enviar');
      repo.onListar = (_) async => throw const ConsultaFailure('Sin conexión');
      await tocar(t, 'Siguiente');
      expect(repo.filtros.last.pagina, 2);
      repo.onListar = (f) async => PaginaPublicaciones(
        items: const [],
        pagina: f.pagina,
        total: 0,
        tamano: 20,
      );
      await tocar(t, 'Reintentar');
      expect(repo.filtros.last.texto, q.texto);
      expect(repo.filtros.last.pagina, 2);
      expect(
        find.text('No encontramos publicaciones con estos filtros.'),
        findsOneWidget,
      );
      await tocar(t, 'Limpiar filtros');
      expect(repo.filtros.last.texto, '');
      expect(repo.filtros.last.tipo, isNull);
      expect(repo.filtros.last.anio, isNull);
      expect(repo.filtros.last.ugel, isNull);
      expect(repo.filtros.last.pagina, 1);
    },
  );
  testWidgets('carga bloquea solicitudes duplicadas y conserva el borrador', (
    t,
  ) async {
    final repo = CatalogoPrueba();
    await abrirCatalogo(t, repo);
    final pending = Completer<PaginaPublicaciones>();
    repo.onListar = (_) => pending.future;
    await t.enterText(find.byType(TextField).last, 'enviada');
    await t.tap(find.text('Aplicar filtros'));
    await t.pump();
    await t.enterText(find.byType(TextField).last, 'borrador');
    await t.testTextInput.receiveAction(TextInputAction.search);
    await t.pump();
    expect(repo.filtros.length, 3); // Una solicitud nueva; Enter no la duplica.
    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    pending.complete(
      const PaginaPublicaciones(items: [], pagina: 1, total: 0, tamano: 20),
    );
    await t.pumpAndSettle();
    expect(
      t.widget<TextField>(find.byType(TextField).last).controller!.text,
      'borrador',
    );
  });
  testWidgets('fallo de ficha permite reintento del mismo ID', (t) async {
    final repo = CatalogoPrueba()
      ..onDetalle = (_) async =>
          throw const ConsultaFailure('Publicación no disponible');
    await abrirCatalogo(t, repo);
    await tocar(t, 'Ver publicación');
    expect(find.text('Publicación no disponible'), findsOneWidget);
    repo.onDetalle = (id) async => publicacionPrueba(id);
    await tocar(t, 'Reintentar');
    expect(repo.ids, ['cronograma', 'cronograma']);
    expect(find.text('Abrir fuente de la publicación'), findsOneWidget);
  });
  testWidgets('cambiar de sección conserva filtros y borrador del catálogo', (
    t,
  ) async {
    final repo = CatalogoPrueba();
    await abrirCatalogo(t, repo);
    await t.enterText(find.byType(TextField).last, 'borrador');
    await t.tap(find.text('Plazas'));
    await t.pumpAndSettle();
    await t.tap(find.text('Explorar'));
    await t.pumpAndSettle();
    expect(
      t.widget<TextField>(find.byType(TextField).last).controller!.text,
      'borrador',
    );
    expect(
      repo.filtros.length,
      2,
    ); // Portada y Explorar cargan sus listados una vez.
  });
  testWidgets('catálogo pendiente no presenta publicaciones ficticias', (
    t,
  ) async {
    await abrirCatalogo(t, const CatalogoPendiente());
    expect(
      find.textContaining('El catálogo está en preparación'),
      findsOneWidget,
    );
    expect(find.text('Cronograma DEMO-001'), findsNothing);
    await tocar(t, 'Reintentar');
    expect(
      find.textContaining('El catálogo está en preparación'),
      findsOneWidget,
    );
  });
  testWidgets('texto ampliado en móvil mantiene filtros accesibles', (t) async {
    await abrirCatalogo(t, CatalogoPrueba(), width: 390, scale: 1.6);
    await tocar(t, 'Ver publicación');
    expect(t.takeException(), isNull);
  });
  testWidgets(
    'desde cita se resuelve documento y versión y se conserva PDF original',
    (t) async {
      final launches = <String>[];
      const channel = MethodChannel('plugins.flutter.io/url_launcher');
      t.binding.defaultBinaryMessenger.setMockMethodCallHandler(channel, (
        call,
      ) async {
        if (call.method == 'launch') {
          launches.add((call.arguments as Map)['url'] as String);
        }
        return true;
      });
      addTearDown(
        () => t.binding.defaultBinaryMessenger.setMockMethodCallHandler(
          channel,
          null,
        ),
      );
      final source = FuenteRespuesta(
        citaId: 'F1',
        documentoId: 'doc-distinto-del-id-publicacion',
        titulo: 'Fuente citada',
        version: 'a' * 64,
        pagina: 2,
        texto: 'Pasaje citado.',
        fuente: Uri.parse('https://example.org/original.pdf'),
      );
      final repo = FakeRepository()
        ..onResponder = (q) async => RespuestaDocumental(
          consulta: q,
          estado: EstadoRespuestaDocumental.respondida,
          afirmaciones: const [
            AfirmacionDocumental(texto: 'Respuesta.', citas: ['F1']),
          ],
          fuentes: {'F1': source},
        );
      final catalogo = CatalogoPrueba();
      await t.pumpWidget(WillakuyApp(repository: repo, catalogo: catalogo));
      await t.pumpAndSettle();
      await t.enterText(find.byType(TextFormField), 'pregunta');
      await t.tap(find.byKey(const ValueKey('enviar-consulta')));
      await t.pumpAndSettle();
      await tocar(t, 'Ver publicación');
      expect(catalogo.documentos, [(source.documentoId, source.version)]);
      expect(
        find.textContaining('La publicación tiene otra versión'),
        findsOneWidget,
      );
      await tocar(t, 'Abrir PDF citado');
      expect(launches, [source.fuente.toString()]);
      await tocar(t, 'Abrir fuente de la publicación');
      expect(launches.last, 'https://example.org/fixtures/cronograma.pdf');
      await t.tap(find.byType(BackButton).last);
      await t.pumpAndSettle();
      expect(find.text('Respuesta con fuente'), findsOneWidget);
    },
  );
}


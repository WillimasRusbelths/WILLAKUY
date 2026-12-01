import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:willakuy_app/app.dart';
import 'package:willakuy_app/domain/consulta_repository.dart';
import 'package:willakuy_app/presentation/documentos_page.dart';

import 'fixtures.dart';

Future<void> documentos(WidgetTester tester, FakeRepository repo) async {
  await tester.pumpWidget(
    MaterialApp(
      home: Scaffold(body: DocumentosPage(repository: repo)),
    ),
  );
}

void main() {
  testWidgets('muestra carga hasta completar la solicitud', (tester) async {
    final pending = Completer<PaginaPlazas>();
    final repo = FakeRepository()..onPlazas = ((_, _) => pending.future);
    await tester.pumpWidget(WillakuyApp(repository: repo));
    await tester.tap(find.text('Plazas'));
    await tester.pump();
    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    pending.complete(
      PaginaPlazas(total: 1, pagina: 1, tamano: 20, plazas: [pruebaPlaza]),
    );
    await tester.pumpAndSettle();
    expect(find.text('Docente de prueba'), findsOneWidget);
  });

  testWidgets('filtra por UGEL y abre detalle del mismo ID con su fuente', (
    tester,
  ) async {
    final repo = FakeRepository();
    await tester.pumpWidget(WillakuyApp(repository: repo));
    await tester.tap(find.text('Plazas'));
    await tester.pumpAndSettle();
    await tester.tap(find.byType(DropdownButtonFormField<String>));
    await tester.pumpAndSettle();
    await tester.tap(find.text('UGEL-DEMO-A').last);
    await tester.pumpAndSettle();
    expect(repo.filtros.last, ('UGEL-DEMO-A', 1));
    await tester.ensureVisible(find.text('Ver detalle').first);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Ver detalle').first);
    await tester.pumpAndSettle();
    expect(repo.ids, ['demo-001']);
    expect(find.text('Estado: VIGENTE'), findsOneWidget);
    expect(
      find.text('https://example.org/fixtures/plazas.csv'),
      findsOneWidget,
    );
    expect(find.text('Abrir fuente'), findsOneWidget);
  });

  testWidgets('paginación envía página y mantiene el filtro', (tester) async {
    final repo = FakeRepository()
      ..onPlazas = ((_, pagina) async => PaginaPlazas(
        total: 21,
        pagina: pagina,
        tamano: 20,
        plazas: [pruebaPlaza],
      ));
    await tester.pumpWidget(WillakuyApp(repository: repo));
    await tester.tap(find.text('Plazas'));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.byTooltip('Página siguiente'));
    await tester.drag(find.byType(ListView).first, const Offset(0, -250));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('Página siguiente'));
    await tester.pumpAndSettle();
    expect(repo.filtros.last, (null, 2));
    expect(find.text('Página 2'), findsOneWidget);
  });

  testWidgets('listado vacío mantiene el filtro y no inventa plazas', (
    tester,
  ) async {
    final repo = FakeRepository()
      ..onPlazas = ((_, pagina) async =>
          PaginaPlazas(total: 0, pagina: pagina, tamano: 20, plazas: []));
    await tester.pumpWidget(WillakuyApp(repository: repo));
    await tester.tap(find.text('Plazas'));
    await tester.pumpAndSettle();
    await tester.tap(find.byType(DropdownButtonFormField<String>));
    await tester.pumpAndSettle();
    await tester.tap(find.text('UGEL-DEMO-B').last);
    await tester.pumpAndSettle();
    expect(find.text('No hay plazas para este filtro.'), findsOneWidget);
    expect(find.text('UGEL-DEMO-B'), findsOneWidget);
    expect(find.text('Ver detalle'), findsNothing);
  });

  testWidgets('error de plazas permite reintentar y recuperarse', (
    tester,
  ) async {
    var fail = true;
    final repo = FakeRepository()
      ..onPlazas = ((_, pagina) async {
        if (fail) throw const ConsultaFailure('Servicio no disponible');
        return PaginaPlazas(
          total: 1,
          pagina: pagina,
          tamano: 20,
          plazas: [pruebaPlaza],
        );
      });
    await tester.pumpWidget(WillakuyApp(repository: repo));
    await tester.tap(find.text('Plazas'));
    await tester.pumpAndSettle();
    expect(find.text('Servicio no disponible'), findsOneWidget);
    expect(find.text('Docente de prueba'), findsNothing);
    fail = false;
    await tester.tap(find.text('Reintentar'));
    await tester.pumpAndSettle();
    expect(find.text('Docente de prueba'), findsOneWidget);
  });

  testWidgets(
    'evidencia presenta título, página, fuente y texto sin ejecutarlo',
    (tester) async {
      final repo = FakeRepository();
      await documentos(tester, repo);
      await tester.enterText(find.byType(TextFormField), 'requisitos');
      await tester.tap(find.text('Buscar evidencia'));
      await tester.pumpAndSettle();
      expect(repo.consultas, ['requisitos']);
      expect(find.text('Documento de prueba'), findsOneWidget);
      expect(find.text('Página 2'), findsOneWidget);
      expect(find.text(pruebaFragmento.texto), findsOneWidget);
      expect(find.text(pruebaFragmento.fuente.toString()), findsOneWidget);
    },
  );

  testWidgets('consulta vacía se valida sin llamar al servicio', (
    tester,
  ) async {
    final repo = FakeRepository();
    await documentos(tester, repo);
    await tester.tap(find.text('Buscar evidencia'));
    await tester.pumpAndSettle();
    expect(find.text('Escribe una consulta.'), findsOneWidget);
    expect(repo.consultas, isEmpty);
  });

  testWidgets('consulta sin evidencia conserva el texto introducido', (
    tester,
  ) async {
    final repo = FakeRepository()..onBuscar = ((_) async => []);
    await documentos(tester, repo);
    await tester.enterText(
      find.byType(TextFormField),
      'consulta sin evidencia',
    );
    await tester.tap(find.text('Buscar evidencia'));
    await tester.pumpAndSettle();
    expect(
      find.text('No hay evidencia disponible para esta consulta.'),
      findsOneWidget,
    );
    expect(
      find.widgetWithText(TextFormField, 'consulta sin evidencia'),
      findsOneWidget,
    );
    expect(find.text('Documento de prueba'), findsNothing);
  });

  testWidgets(
    'reintento documental conserva la consulta enviada aunque se edite',
    (tester) async {
      var fail = true;
      final repo = FakeRepository()
        ..onBuscar = ((_) async {
          if (fail) throw const ConsultaFailure('No disponible');
          return [pruebaFragmento];
        });
      await documentos(tester, repo);
      await tester.enterText(find.byType(TextFormField), 'consulta original');
      await tester.tap(find.text('Buscar evidencia'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextFormField), 'texto editado');
      fail = false;
      await tester.tap(find.text('Reintentar'));
      await tester.pumpAndSettle();
      expect(repo.consultas, ['consulta original', 'consulta original']);
      expect(
        tester
            .widget<TextFormField>(find.byType(TextFormField))
            .controller!
            .text,
        'consulta original',
      );
      expect(find.text('Página 2'), findsOneWidget);
    },
  );
}

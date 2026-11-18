import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:willakuy_app/domain/consulta_repository.dart';
import 'package:willakuy_app/presentation/documentos_page.dart';
import 'package:willakuy_app/presentation/widgets/source_link.dart';

import 'fixtures.dart';

void main() {
  testWidgets('distingue fuentes homónimas y limpia una búsqueda vacía', (
    tester,
  ) async {
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(900, 1000);
    addTearDown(tester.view.resetDevicePixelRatio);
    addTearDown(tester.view.resetPhysicalSize);

    final otro = Fragmento(
      documentoId: 'doc-demo-002',
      titulo: pruebaFragmento.titulo,
      version: 'b' * 64,
      pagina: 3,
      texto: 'Pasaje del segundo documento.',
      fuente: Uri.parse('https://example.org/fixtures/otro.pdf'),
      puntuacion: 0.8,
    );
    final repo = FakeRepository()
      ..onBuscar = (consulta) async =>
          consulta == 'convocatorias' ? [pruebaFragmento, otro] : [];
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(body: DocumentosPage(repository: repo)),
      ),
    );

    final campo = find.byType(TextFormField);
    await tester.enterText(campo, 'convocatorias');
    await tester.tap(find.text('Buscar evidencia'));
    await tester.pumpAndSettle();

    expect(find.text(pruebaFragmento.titulo), findsNWidgets(2));
    for (final fragmento in [pruebaFragmento, otro]) {
      final id = find.text('Documento ID ${fragmento.documentoId}');
      final tarjeta = find.ancestor(of: id, matching: find.byType(Card));
      expect(tarjeta, findsOneWidget);
      expect(
        find.descendant(
          of: tarjeta,
          matching: find.text('Versión ${fragmento.version}'),
        ),
        findsOneWidget,
      );
      expect(
        find.descendant(
          of: tarjeta,
          matching: find.text('Página ${fragmento.pagina}'),
        ),
        findsOneWidget,
      );
      final enlace = find.descendant(
        of: tarjeta,
        matching: find.byType(SourceLink),
      );
      expect(tester.widget<SourceLink>(enlace).uri, fragmento.fuente);
    }

    await tester.enterText(campo, 'sin resultados');
    await tester.testTextInput.receiveAction(TextInputAction.search);
    await tester.pumpAndSettle();

    expect(repo.consultas, ['convocatorias', 'sin resultados']);
    expect(
      find.text('No hay evidencia disponible para esta consulta.'),
      findsOneWidget,
    );
    expect(find.byType(SourceLink), findsNothing);
    expect(find.text(pruebaFragmento.titulo), findsNothing);
  });
}

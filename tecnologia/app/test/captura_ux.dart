// Capturas de revisión UX con datos sintéticos de test. Escribe en build/ux (ignorado).
// Ejecutar explícitamente con: flutter test --update-goldens test/captura_ux.dart
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:willakuy_app/app.dart';
import 'package:willakuy_app/domain/respuesta_documental.dart';
import 'catalogo_fixtures.dart';
import 'fixtures.dart';

final _fuente = FuenteRespuesta(
  citaId: 'F1',
  documentoId: 'demo-001',
  titulo: 'Convocatoria DEMO-001 · Datos de demostración',
  version: 'a' * 64,
  pagina: 2,
  texto:
      'La convocatoria de demostración solicita el formulario y los anexos indicados en sus bases.',
  fuente: Uri.parse('https://example.org/fixtures/demo.pdf'),
);

Future<void> _fuentes() async {
  await (FontLoader('RobotoLocal')
        ..addFont(rootBundle.load('assets/fonts/Roboto-Regular.ttf'))
        ..addFont(rootBundle.load('assets/fonts/Roboto-Bold.ttf')))
      .load();
  await (FontLoader(
    'MaterialIcons',
  )..addFont(rootBundle.load('fonts/MaterialIcons-Regular.otf'))).load();
}

void main() {
  for (final (ancho, nombre) in [(1440.0, 'web'), (390.0, 'movil')]) {
    for (final pantalla in [
      'inicio',
      'consulta',
      'explorar',
      'ficha',
      'plazas',
      'detalle',
    ]) {
      testWidgets('$nombre $pantalla', (t) async {
        t.view.devicePixelRatio = 1;
        t.view.physicalSize = Size(ancho, ancho > 900 ? 1000 : 844);
        addTearDown(t.view.resetDevicePixelRatio);
        addTearDown(t.view.resetPhysicalSize);
        await _fuentes();
        final repo = FakeRepository()
          ..onResponder = (q) async => RespuestaDocumental(
            consulta: q,
            estado: EstadoRespuestaDocumental.respondida,
            afirmaciones: const [
              AfirmacionDocumental(
                texto:
                    'Presenta el formulario y los anexos indicados en las bases de la convocatoria de demostración.',
                citas: ['F1'],
              ),
            ],
            fuentes: {'F1': _fuente},
          );
        await t.pumpWidget(
          WillakuyApp(repository: repo, catalogo: CatalogoPrueba()),
        );
        await t.pumpAndSettle();
        if (pantalla == 'consulta') {
          await t.enterText(
            find.byType(TextFormField).first,
            '¿Qué documentos debo presentar?',
          );
          await t.tap(find.byKey(const ValueKey('enviar-consulta')));
          await t.pumpAndSettle();
        } else if (pantalla == 'explorar' || pantalla == 'ficha') {
          await t.tap(find.text('Explorar').first);
          await t.pumpAndSettle();
          if (pantalla == 'ficha') {
            await t.ensureVisible(find.text('Ver publicación').first);
            await t.pumpAndSettle();
            await t.tap(find.text('Ver publicación').first);
            await t.pumpAndSettle();
          }
        } else if (pantalla == 'plazas' || pantalla == 'detalle') {
          await t.tap(find.text('Plazas').first);
          await t.pumpAndSettle();
          if (pantalla == 'detalle') {
            await t.ensureVisible(find.text('Ver detalle').first);
            await t.pumpAndSettle();
            await t.tap(find.text('Ver detalle').first);
            await t.pumpAndSettle();
          }
        }
        expect(t.takeException(), isNull);
        await expectLater(
          find.byType(MaterialApp),
          matchesGoldenFile('../build/ux/$nombre-$pantalla.png'),
        );
      });
    }
  }
}

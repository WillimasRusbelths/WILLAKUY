// Capturas del motor Flutter, con datos sintéticos solo de test.
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:willakuy_app/app.dart';
import 'catalogo_fixtures.dart';
import 'fixtures.dart';

void main() {
  for (final width in [1440.0, 390.0]) {
    for (final ficha in [false, true]) {
      testWidgets('captura $width ficha $ficha', (t) async {
        t.view.devicePixelRatio = 1;
        t.view.physicalSize = Size(width, 1100);
        addTearDown(t.view.resetDevicePixelRatio);
        addTearDown(t.view.resetPhysicalSize);
        await (FontLoader('RobotoLocal')
              ..addFont(rootBundle.load('assets/fonts/Roboto-Regular.ttf'))
              ..addFont(rootBundle.load('assets/fonts/Roboto-Bold.ttf')))
            .load();
        await (FontLoader(
          'MaterialIcons',
        )..addFont(rootBundle.load('fonts/MaterialIcons-Regular.otf'))).load();
        await t.pumpWidget(
          WillakuyApp(repository: FakeRepository(), catalogo: CatalogoPrueba()),
        );
        await t.pumpAndSettle();
        await t.tap(find.text('Explorar'));
        await t.pumpAndSettle();
        if (ficha) {
          await t.ensureVisible(find.text('Ver publicación'));
          await t.pumpAndSettle();
          await t.tap(find.text('Ver publicación'));
          await t.pumpAndSettle();
        }
        expect(t.takeException(), isNull);
        await expectLater(
          find.byType(MaterialApp),
          matchesGoldenFile(
            '../../../docs/00-gestion/evidencia-williams-2-2/${width > 900 ? 'web' : 'movil'}-${ficha ? 'ficha' : 'explorar'}.png',
          ),
        );
      });
    }
  }
}

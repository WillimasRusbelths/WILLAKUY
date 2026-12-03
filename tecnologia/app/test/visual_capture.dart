// Capturas reproducibles del cliente Flutter con repositorio sintético de pruebas.
// Ejecutar explícitamente con flutter test --update-goldens test/visual_capture.dart.
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:willakuy_app/app.dart';
import 'package:willakuy_app/domain/consulta_repository.dart';
import 'package:willakuy_app/domain/respuesta_documental.dart';
import 'fixtures.dart';

void main() {
  for (final viewport in [(1440.0, 1000.0, 'web'), (390.0, 1000.0, 'movil')]) {
    for (final state in ['inicio', 'consulta', 'fallo']) {
      testWidgets('${viewport.$3} $state', (tester) async {
        tester.view.devicePixelRatio = 1;
        tester.view.physicalSize = Size(viewport.$1, viewport.$2);
        addTearDown(tester.view.resetDevicePixelRatio);
        addTearDown(tester.view.resetPhysicalSize);
        final fonts = FontLoader('RobotoLocal')
          ..addFont(rootBundle.load('assets/fonts/Roboto-Regular.ttf'))
          ..addFont(rootBundle.load('assets/fonts/Roboto-Bold.ttf'));
        await fonts.load();
        await (FontLoader(
          'MaterialIcons',
        )..addFont(rootBundle.load('fonts/MaterialIcons-Regular.otf'))).load();
        final source = FuenteRespuesta(
          citaId: 'F1',
          documentoId: 'demo-001',
          titulo: 'Convocatoria DEMO-001 · Datos de demostración',
          version: 'a' * 64,
          pagina: 2,
          texto:
              'La convocatoria de demostración solicita el formulario y los anexos indicados en sus bases.',
          fuente: Uri.parse('https://example.org/fixtures/demo.pdf'),
        );
        final repo = FakeRepository()
          ..onResponder = (q) async {
            if (state == 'fallo') {
              throw RespuestaFailure(
                'La generación no está disponible. Puedes consultar las fuentes.',
                codigo: CodigoFalloRespuesta.generacionNoDisponible,
                idSolicitud: 'demo-visual',
                fuentes: {'F1': source},
              );
            }
            return RespuestaDocumental(
              consulta: q,
              estado: EstadoRespuestaDocumental.respondida,
              afirmaciones: const [
                AfirmacionDocumental(
                  texto:
                      'Presenta el formulario y los anexos indicados en las bases de la convocatoria de demostración.',
                  citas: ['F1'],
                ),
              ],
              fuentes: {'F1': source},
            );
          };
        await tester.pumpWidget(WillakuyApp(repository: repo));
        await tester.pumpAndSettle();
        if (state != 'inicio') {
          await tester.enterText(
            find.byType(TextFormField),
            '¿Qué documentos debo presentar?',
          );
          await tester.tap(find.byKey(const ValueKey('enviar-consulta')));
          await tester.pumpAndSettle();
        }
        expect(tester.takeException(), isNull);
        await expectLater(
          find.byType(MaterialApp),
          matchesGoldenFile(
            '../../../docs/00-gestion/evidencia-piloto-williams-1-7/${viewport.$3}-$state-revisado.png',
          ),
        );
      });
    }
  }
}

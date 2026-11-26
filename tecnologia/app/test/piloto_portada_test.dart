import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:willakuy_app/app.dart';
import 'package:willakuy_app/domain/consulta_repository.dart';
import 'package:willakuy_app/domain/respuesta_documental.dart';
import 'fixtures.dart';

final fuente = FuenteRespuesta(
  citaId: 'F1',
  documentoId: 'demo',
  titulo: 'Convocatoria sintética',
  version: 'a' * 64,
  pagina: 2,
  texto: 'El formulario figura en la página dos.',
  fuente: Uri.parse('https://example.org/fixtures/demo.pdf'),
);

RespuestaDocumental respuesta(String q) => RespuestaDocumental(
  consulta: q,
  estado: EstadoRespuestaDocumental.respondida,
  afirmaciones: const [
    AfirmacionDocumental(texto: 'Presenta el formulario.', citas: ['F1']),
  ],
  fuentes: {'F1': fuente},
);

Future<void> abrir(
  WidgetTester tester,
  FakeRepository repo,
  double width, {
  double scale = 1,
}) async {
  tester.view.devicePixelRatio = 1;
  tester.view.physicalSize = Size(width, 1000);
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
  await tester.pumpWidget(WillakuyApp(repository: repo));
  if (scale != 1) {
    final context = tester.element(find.byType(Scaffold).first);
    final data = MediaQuery.of(
      context,
    ).copyWith(textScaler: TextScaler.linear(scale));
    await tester.pumpWidget(
      MediaQuery(
        data: data,
        child: WillakuyApp(repository: repo),
      ),
    );
  }
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('el compositor sigue accesible y permite una segunda consulta', (
    tester,
  ) async {
    final semantics = tester.ensureSemantics();
    final repo = FakeRepository()..onResponder = (q) async => respuesta(q);
    await abrir(tester, repo, 1440);
    final portada = tester.state<FormState>(find.byType(Form));
    void comprobarCampo() {
      final node = tester.getSemantics(
        find.descendant(
          of: find.byType(TextFormField),
          matching: find.byType(EditableText),
        ),
      );
      expect(node.getSemanticsData().label, contains('Consulta documental'));
      expect(node.getSemanticsData().flagsCollection.isTextField, isTrue);
    }

    comprobarCampo();
    await tester.enterText(find.byType(TextFormField), 'primera consulta');
    await tester.tap(find.byKey(const ValueKey('enviar-consulta')));
    await tester.pumpAndSettle();
    expect(tester.state<FormState>(find.byType(Form)), isNot(same(portada)));
    comprobarCampo();
    await tester.enterText(find.byType(TextFormField), 'segunda consulta');
    await tester.testTextInput.receiveAction(TextInputAction.search);
    await tester.pumpAndSettle();
    comprobarCampo();
    expect(repo.preguntas, ['primera consulta', 'segunda consulta']);
    expect(tester.takeException(), isNull);
    semantics.dispose();
  });

  for (final width in [320.0, 390.0, 1440.0]) {
    testWidgets(
      'portada y consulta adaptables a $width con apertura de la fuente declarada',
      (tester) async {
        final launches = <String>[];
        const channel = MethodChannel('plugins.flutter.io/url_launcher');
        tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
          channel,
          (call) async {
            if (call.method == 'launch') {
              launches.add((call.arguments as Map)['url'] as String);
              return true;
            }
            return true;
          },
        );
        addTearDown(
          () => tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
            channel,
            null,
          ),
        );
        final repo = FakeRepository()..onResponder = (q) async => respuesta(q);
        await abrir(tester, repo, width);
        expect(
          find.text('Información clara. /'),
          width >= 1440 ? findsOneWidget : findsNothing,
        );
        expect(find.text('Publicaciones recientes'), findsOneWidget);
        expect(find.byType(DropdownButton), findsNothing);
        expect(find.text('Responder'), findsNothing);
        await tester.tap(find.text('Requisitos'));
        expect(repo.preguntas, isEmpty);
        await tester.ensureVisible(
          find.byKey(const ValueKey('enviar-consulta')),
        );
        await tester.pumpAndSettle();
        await tester.tap(find.byKey(const ValueKey('enviar-consulta')));
        await tester.pumpAndSettle();
        expect(repo.preguntas, ['¿Qué requisitos se indican para postular?']);
        expect(
          find.textContaining('Presenta el formulario.', findRichText: true),
          findsOneWidget,
        );
        await tester.ensureVisible(find.text('Abrir PDF'));
        await tester.pumpAndSettle();
        await tester.tap(find.text('Abrir PDF'));
        await tester.pumpAndSettle();
        expect(launches, [fuente.fuente.toString()]);
        expect(find.text('Página 2'), findsOneWidget);
        expect(tester.takeException(), isNull);
      },
    );
  }

  testWidgets('fallo con fuentes y reintento conservan pregunta', (
    tester,
  ) async {
    final pending = Completer<RespuestaDocumental>();
    final repo = FakeRepository()..onResponder = (_) => pending.future;
    await abrir(tester, repo, 390);
    await tester.enterText(find.byType(TextFormField), 'consulta original');
    await tester.tap(find.byKey(const ValueKey('enviar-consulta')));
    await tester.pump();
    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    expect(
      tester.widget<TextFormField>(find.byType(TextFormField)).enabled,
      isFalse,
    );
    pending.completeError(
      RespuestaFailure(
        'Generación no disponible',
        codigo: CodigoFalloRespuesta.generacionNoDisponible,
        idSolicitud: 'demo',
        fuentes: {'F1': fuente},
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Evidencia recuperada'), findsOneWidget);
    expect(find.text('“${fuente.texto}”'), findsOneWidget);
    await tester.enterText(find.byType(TextFormField), 'borrador');
    repo.onResponder = (q) async => RespuestaDocumental(
      consulta: q,
      estado: EstadoRespuestaDocumental.sinEvidencia,
      afirmaciones: const [],
      fuentes: const {},
    );
    await tester.ensureVisible(find.text('Reintentar'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Reintentar'));
    await tester.pumpAndSettle();
    expect(repo.preguntas, ['consulta original', 'consulta original']);
    expect(
      find.text('No hay evidencia suficiente para responder esta consulta.'),
      findsOneWidget,
    );
    expect(find.text('“${fuente.texto}”'), findsNothing);
    expect(tester.takeException(), isNull);
  });

  testWidgets('accesos a plazas y SIDWARI y navegación conservan el borrador', (
    tester,
  ) async {
    await abrir(tester, FakeRepository(), 390);
    await tester.enterText(find.byType(TextFormField), 'mi borrador');
    await Scrollable.ensureVisible(
      tester.element(find.text('Consultar plazas')),
      alignment: .5,
    );
    await tester.pumpAndSettle();
    await tester.drag(find.byType(ListView).first, const Offset(0, -500));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Consultar plazas'));
    await tester.pumpAndSettle();
    expect(find.text('Docente de prueba'), findsOneWidget);
    await tester.tap(find.text('Consultar'));
    await tester.pumpAndSettle();
    expect(
      tester.widget<TextFormField>(find.byType(TextFormField)).controller!.text,
      'mi borrador',
    );
    expect(find.text('Ir a SIDWARI'), findsOneWidget);
  });
  testWidgets(
    'cita selecciona su fuente y volver restaura portada y navegación',
    (tester) async {
      final repo = FakeRepository()..onResponder = (q) async => respuesta(q);
      await abrir(tester, repo, 390);
      final navigation = tester.widget<NavigationBar>(
        find.byType(NavigationBar),
      );
      final destinations = navigation.destinations
          .cast<NavigationDestination>();
      expect(destinations.map((d) => d.label), [
        'Consultar',
        'Explorar',
        'Plazas',
        'Seguimientos',
      ]);
      expect(destinations.map((d) => d.enabled), [true, false, true, false]);
      await tester.enterText(find.byType(TextFormField), 'mi pregunta');
      await tester.tap(find.byKey(const ValueKey('enviar-consulta')));
      await tester.pumpAndSettle();
      expect(find.byType(NavigationBar), findsNothing);
      expect(find.text('mi pregunta'), findsOneWidget);
      expect(
        tester
            .widget<TextFormField>(find.byType(TextFormField))
            .controller!
            .text,
        isEmpty,
      );
      await tester.tap(find.byTooltip('Ver cita F1'));
      await tester.pumpAndSettle();
      final selected = find.byWidgetPredicate(
        (w) =>
            w is AnimatedContainer &&
            w.decoration is BoxDecoration &&
            (w.decoration! as BoxDecoration).border is Border &&
            ((w.decoration! as BoxDecoration).border! as Border).top.width == 2,
      );
      expect(selected, findsOneWidget);
      await tester.tap(find.byTooltip('Volver al inicio'));
      await tester.pumpAndSettle();
      expect(find.text('Publicaciones recientes'), findsOneWidget);
      expect(find.byType(NavigationBar), findsOneWidget);
      expect(find.text(fuente.titulo), findsNothing);
      expect(repo.preguntas, ['mi pregunta']);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'volver mientras carga no publica una respuesta tardía ni duplica el envío',
    (tester) async {
      final pending = Completer<RespuestaDocumental>();
      final repo = FakeRepository()..onResponder = (_) => pending.future;
      await abrir(tester, repo, 390);
      await tester.enterText(find.byType(TextFormField), 'primera pregunta');
      final send = tester
          .widget<IconButton>(find.byKey(const ValueKey('enviar-consulta')))
          .onPressed!;
      await tester.testTextInput.receiveAction(TextInputAction.search);
      send();
      await tester.pump();
      expect(repo.preguntas, ['primera pregunta']);
      await tester.tap(find.byTooltip('Volver al inicio'));
      await tester.pump();
      expect(
        tester.widget<TextFormField>(find.byType(TextFormField)).enabled,
        isFalse,
      );
      pending.complete(respuesta('primera pregunta'));
      await tester.pumpAndSettle();
      expect(find.text('Publicaciones recientes'), findsOneWidget);
      expect(
        find.textContaining('Presenta el formulario.', findRichText: true),
        findsNothing,
      );
      expect(
        tester.widget<TextFormField>(find.byType(TextFormField)).enabled,
        isTrue,
      );
      expect(tester.takeException(), isNull);
    },
  );
  testWidgets(
    'el menú permite buscar fragmentos desde inicio sin llamar al generador',
    (tester) async {
      final repo = FakeRepository();
      await abrir(tester, repo, 1440);
      await tester.tap(find.byTooltip('Modo de consulta'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Buscar fragmentos'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextFormField), 'formulario');
      await tester.tap(find.byKey(const ValueKey('enviar-consulta')));
      await tester.pumpAndSettle();
      expect(repo.consultas, ['formulario']);
      expect(repo.preguntas, isEmpty);
      expect(find.text('Documento de prueba'), findsOneWidget);
      expect(find.text('Página 2'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );
}

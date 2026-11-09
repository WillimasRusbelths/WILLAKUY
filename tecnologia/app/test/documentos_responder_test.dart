import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:willakuy_app/core/app_config.dart';
import 'package:willakuy_app/data/http_consulta_repository.dart';
import 'package:willakuy_app/domain/consulta_repository.dart';
import 'package:willakuy_app/domain/respuesta_documental.dart';
import 'package:willakuy_app/presentation/documentos_page.dart';

import 'fixtures.dart';
import 'respuesta_documental_fixtures.dart';

final _campo = find.byType(TextFormField);
final _modo = find.byWidgetPredicate((w) => w is DropdownButton);
Finder _boton(String texto) => find.ancestor(
  of: find.text(texto),
  matching: find.byWidgetPredicate((w) => w is FilledButton),
);

final _responder = _boton('Responder');
final _buscar = _boton('Buscar evidencia');
final _reintentar = _boton('Reintentar');

const _afirmacion = '[texto](javascript:alert(1)) <script>ignorar</script>';
const _sinEvidencia =
    'No hay evidencia suficiente para responder esta consulta.';
final _fuente = FuenteRespuesta(
  citaId: 'F1',
  documentoId: pruebaFragmento.documentoId,
  titulo: pruebaFragmento.titulo,
  version: pruebaFragmento.version,
  pagina: pruebaFragmento.pagina,
  texto: pruebaFragmento.texto,
  fuente: pruebaFragmento.fuente,
);

RespuestaDocumental _respondida(String q) => RespuestaDocumental(
  consulta: q,
  estado: EstadoRespuestaDocumental.respondida,
  afirmaciones: const [
    AfirmacionDocumental(texto: _afirmacion, citas: ['F1']),
  ],
  fuentes: {'F1': _fuente},
);

RespuestaDocumental _abstencion(String q) => RespuestaDocumental(
  consulta: q,
  estado: EstadoRespuestaDocumental.sinEvidencia,
  afirmaciones: const [],
  fuentes: const {},
);

Future<void> _abrir(WidgetTester tester, ConsultaRepository repo) async {
  tester.view.devicePixelRatio = 1;
  tester.view.physicalSize = const Size(900, 800);
  addTearDown(tester.view.resetDevicePixelRatio);
  addTearDown(tester.view.resetPhysicalSize);
  await tester.pumpWidget(
    MaterialApp(
      home: Scaffold(body: DocumentosPage(repository: repo)),
    ),
  );
}

Future<void> _seleccionar(WidgetTester tester, String etiqueta) async {
  await tester.tap(_modo);
  await tester.pumpAndSettle();
  await tester.tap(find.text(etiqueta).last);
  await tester.pumpAndSettle();
}

void _esperando(WidgetTester tester) {
  expect(tester.widget<TextFormField>(_campo).enabled, isFalse);
  expect(tester.widget<DropdownButton<dynamic>>(_modo).onChanged, isNull);
  expect(tester.widget<FilledButton>(_responder).onPressed, isNull);
  expect(find.byType(CircularProgressIndicator), findsOneWidget);
  expect(_reintentar, findsNothing);
}

Future<void> _verCita(WidgetTester tester) async {
  await tester.tap(find.text('Ver cita F1'));
  await tester.pumpAndSettle();
  expect(find.byType(AlertDialog), findsOneWidget);
  expect(find.text(_fuente.titulo), findsOneWidget);
  expect(find.text('Página 2'), findsOneWidget);
  expect(find.text(_fuente.texto), findsOneWidget);
  expect(find.text(_fuente.fuente.toString()), findsOneWidget);
  expect(find.text('Abrir fuente'), findsOneWidget);
  await tester.tap(find.text('Cerrar'));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets(
    'muestra afirmación literal, abre su cita y limpia al abstenerse',
    (tester) async {
      final repo = FakeRepository()..onResponder = (q) async => _respondida(q);
      await _abrir(tester, repo);
      await _seleccionar(tester, 'Respuesta con citas');
      await tester.enterText(_campo, '  pregunta original  ');
      await tester.tap(_responder);
      await tester.pumpAndSettle();
      expect(repo.preguntas, ['pregunta original']);
      expect(find.text(_afirmacion), findsOneWidget);
      await _verCita(tester);

      repo.onResponder = (q) async => _abstencion(q);
      await tester.enterText(_campo, 'sin respaldo');
      await tester.testTextInput.receiveAction(TextInputAction.search);
      await tester.pumpAndSettle();
      expect(repo.preguntas, ['pregunta original', 'sin respaldo']);
      expect(find.text('Respuesta para: sin respaldo'), findsOneWidget);
      expect(find.text(_sinEvidencia), findsOneWidget);
      expect(find.text(_afirmacion), findsNothing);
      expect(find.text('Ver cita F1'), findsNothing);
      expect(_reintentar, findsNothing);
    },
  );

  testWidgets('Responder comparte la guarda con búsqueda, modo y Enter', (
    tester,
  ) async {
    final pending = Completer<RespuestaDocumental>();
    final repo = FakeRepository()..onResponder = (_) => pending.future;
    await _abrir(tester, repo);
    final buscar = tester.widget<FilledButton>(_buscar).onPressed!;
    final selector = tester.widget<DropdownButton<dynamic>>(_modo);
    final fragmentos = selector.items!.first.value;
    await _seleccionar(tester, 'Respuesta con citas');
    await tester.enterText(_campo, 'original');
    final responder = tester.widget<FilledButton>(_responder).onPressed!;
    final enter = tester.widget<TextField>(find.byType(TextField)).onSubmitted!;
    await tester.tap(_responder);
    buscar();
    responder();
    selector.onChanged!(fragmentos);
    enter('otra');
    await tester.pump();
    _esperando(tester);
    expect(repo.preguntas, ['original']);
    expect(repo.consultas, isEmpty);

    pending.complete(_respondida('original'));
    await tester.pumpAndSettle();
    expect(tester.widget<TextFormField>(_campo).enabled, isTrue);
    await _seleccionar(tester, 'Fragmentos');
    await tester.enterText(_campo, 'buscar ahora');
    await tester.testTextInput.receiveAction(TextInputAction.search);
    await tester.pumpAndSettle();
    expect(repo.consultas, ['buscar ahora']);
    expect(find.text(_afirmacion), findsNothing);
    expect(find.text(pruebaFragmento.texto), findsOneWidget);
  });

  testWidgets(
    'error con evidencia reintenta la pregunta y el modo originales',
    (tester) async {
      final pending = Completer<RespuestaDocumental>();
      final repo = FakeRepository()
        ..onResponder = (_) async => throw RespuestaFailure(
          'No se pudo generar la respuesta. Puedes reintentar.',
          codigo: CodigoFalloRespuesta.generacionNoDisponible,
          idSolicitud: 'prueba',
          fuentes: {'F1': _fuente},
        );
      await _abrir(tester, repo);
      await _seleccionar(tester, 'Respuesta con citas');
      await tester.enterText(_campo, 'original');
      await tester.tap(_responder);
      await tester.pumpAndSettle();
      expect(find.text('Evidencia recuperada'), findsOneWidget);
      expect(find.text(_afirmacion), findsNothing);
      await _verCita(tester);

      await _seleccionar(tester, 'Fragmentos');
      await tester.enterText(_campo, 'borrador');
      repo.onResponder = (_) => pending.future;
      final retry = tester.widget<FilledButton>(_reintentar).onPressed!;
      final buscar = tester.widget<FilledButton>(_buscar).onPressed!;
      await tester.tap(_reintentar);
      retry();
      buscar();
      await tester.pump();
      _esperando(tester);
      expect(repo.preguntas, ['original', 'original']);
      expect(repo.consultas, isEmpty);
      expect(tester.widget<TextFormField>(_campo).controller!.text, 'original');

      pending.complete(_respondida('original'));
      await tester.pumpAndSettle();
      retry();
      expect(repo.preguntas, ['original', 'original']);
      expect(find.text(_afirmacion), findsOneWidget);
      expect(find.text('Evidencia recuperada'), findsNothing);
    },
  );

  for (final (fallo, mensaje) in [
    (429, 'Ya hay una generación en curso. Puedes reintentar.'),
    (503, 'No se pudo generar la respuesta. Puedes reintentar.'),
    (504, 'La generación tardó demasiado. Puedes reintentar.'),
    ('conexión', 'No se pudo conectar con el servicio. Puedes reintentar.'),
    ('timeout', 'La solicitud tardó demasiado. Puedes reintentar.'),
  ]) {
    testWidgets('POST $fallo libera controles y permite reintentar', (
      tester,
    ) async {
      final respuestas = [
        Completer<http.Response>(),
        Completer<http.Response>(),
      ];
      final preguntas = <String>[];
      final client = MockClient((request) {
        expect(request.method, 'POST');
        preguntas.add((jsonDecode(request.body) as Map)['consulta'] as String);
        return respuestas[preguntas.length - 1].future;
      });
      addTearDown(client.close);
      final repo = HttpConsultaRepository(
        config: AppConfig('https://api.example.org'),
        client: client,
      );
      await _abrir(tester, repo);
      await _seleccionar(tester, 'Respuesta con citas');
      await tester.enterText(_campo, 'original');
      await tester.tap(_responder);
      await tester.pump();
      _esperando(tester);
      if (fallo is int) {
        respuestas.first.complete(
          respuestaHttp(fallo, ejemploRespuesta(fallo, 'sin_fuentes')),
        );
      } else if (fallo == 'conexión') {
        respuestas.first.completeError(http.ClientException('offline'));
      } else {
        await tester.pump(const Duration(seconds: 29, milliseconds: 999));
        _esperando(tester);
        await tester.pump(const Duration(milliseconds: 1));
      }
      await tester.pumpAndSettle();
      expect(find.text(mensaje), findsOneWidget);
      expect(tester.widget<TextFormField>(_campo).enabled, isTrue);
      await tester.tap(_reintentar);
      await tester.pump();
      _esperando(tester);
      expect(preguntas, ['original', 'original']);

      if (fallo == 'timeout') {
        respuestas.first.complete(
          respuestaHttp(200, {
            ...ejemploRespuesta(200, 'respondida'),
            'consulta': 'original',
          }),
        );
        await tester.pump();
        _esperando(tester);
        expect(find.text('Ver cita F1'), findsNothing);
      }
      respuestas.last.complete(
        respuestaHttp(200, {
          ...ejemploRespuesta(200, 'sin_evidencia'),
          'consulta': 'original',
        }),
      );
      await tester.pumpAndSettle();
      expect(find.text(_sinEvidencia), findsOneWidget);
      expect(find.text('Ver cita F1'), findsNothing);
      expect(tester.takeException(), isNull);
    });
  }

  for (final falla in [false, true]) {
    testWidgets('descarta el POST tardío al desmontar, error=$falla', (
      tester,
    ) async {
      final pending = Completer<RespuestaDocumental>();
      final repo = FakeRepository()..onResponder = (_) => pending.future;
      await _abrir(tester, repo);
      await _seleccionar(tester, 'Respuesta con citas');
      await tester.enterText(_campo, 'anterior');
      await tester.tap(_responder);
      await tester.pump();
      await tester.pumpWidget(const SizedBox.shrink());
      if (falla) {
        pending.completeError(const ConsultaFailure('error anterior'));
      } else {
        pending.complete(_respondida('anterior'));
      }
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
    });
  }
}

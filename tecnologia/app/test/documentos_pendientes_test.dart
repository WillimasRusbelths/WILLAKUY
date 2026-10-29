import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:willakuy_app/core/app_config.dart';
import 'package:willakuy_app/data/http_consulta_repository.dart';
import 'package:willakuy_app/domain/consulta_repository.dart';
import 'package:willakuy_app/presentation/documentos_page.dart';

import 'fixtures.dart';

final _campo = find.byType(TextFormField);
final _buscar = find.ancestor(
  of: find.text('Buscar evidencia'),
  matching: find.byWidgetPredicate((widget) => widget is FilledButton),
);
final _reintentar = find.ancestor(
  of: find.text('Reintentar'),
  matching: find.byWidgetPredicate((widget) => widget is FilledButton),
);

Future<void> _abrir(WidgetTester tester, ConsultaRepository repo) =>
    tester.pumpWidget(
      MaterialApp(
        home: Scaffold(body: DocumentosPage(repository: repo)),
      ),
    );

void _esperando(WidgetTester tester) {
  expect(tester.widget<TextFormField>(_campo).enabled, isFalse);
  expect(tester.widget<FilledButton>(_buscar).onPressed, isNull);
  expect(find.byType(CircularProgressIndicator), findsOneWidget);
  expect(_reintentar, findsNothing);
}

void _disponible(WidgetTester tester) {
  expect(tester.widget<TextFormField>(_campo).enabled, isTrue);
  expect(tester.widget<FilledButton>(_buscar).onPressed, isNotNull);
  expect(find.byType(CircularProgressIndicator), findsNothing);
}

http.Response _respuesta(String consulta) => http.Response(
  jsonEncode({'consulta': consulta, 'resultados': fixture()['resultados']}),
  200,
  headers: {'content-type': 'application/json; charset=utf-8'},
);

void main() {
  for (final primero in ['botón', 'Enter']) {
    testWidgets('guarda común ante $primero y eventos repetidos antes del frame', (
      tester,
    ) async {
      final pending = Completer<List<Fragmento>>();
      final repo = FakeRepository()..onBuscar = ((_) => pending.future);
      await _abrir(tester, repo);
      await tester.enterText(_campo, '  consulta original  ');
      // Capturar callbacks permite simular eventos que llegan antes del rebuild.
      final pulsar = tester.widget<FilledButton>(_buscar).onPressed!;
      final enviar = tester
          .widget<TextField>(find.byType(TextField))
          .onSubmitted!;
      if (primero == 'Enter') {
        await tester.testTextInput.receiveAction(TextInputAction.search);
      } else {
        await tester.tap(_buscar);
      }
      pulsar();
      enviar('otra consulta');
      pulsar();
      expect(repo.consultas, ['consulta original']);
      await tester.pump();
      _esperando(tester);
      expect(
        tester.widget<TextFormField>(_campo).controller!.text,
        'consulta original',
      );
      expect(find.text('Resultados para: consulta original'), findsOneWidget);
      // Incluso callbacks capturados antes de deshabilitarse respetan la guarda.
      enviar('otra consulta');
      expect(repo.consultas, ['consulta original']);
      pending.complete([pruebaFragmento]);
      await tester.pumpAndSettle();
      _disponible(tester);
      expect(find.text('Página 2'), findsOneWidget);
    });
  }

  for (final (nombre, resultado, error)
      in <(String, List<Fragmento>?, Object?)>[
        ('éxito', [pruebaFragmento], null),
        ('vacío', [], null),
        ('error', null, const ConsultaFailure('No disponible')),
        ('error inesperado', null, StateError('fallo de prueba')),
      ]) {
    testWidgets('libera interacción tras $nombre y permite otra consulta', (
      tester,
    ) async {
      final pending = Completer<List<Fragmento>>();
      final repo = FakeRepository()..onBuscar = ((_) => pending.future);
      await _abrir(tester, repo);
      await tester.enterText(_campo, 'primera');
      await tester.tap(_buscar);
      await tester.pump();
      _esperando(tester);
      if (error != null) {
        pending.completeError(error);
      } else {
        pending.complete(resultado!);
      }
      await tester.pumpAndSettle();
      _disponible(tester);
      if (error != null) {
        expect(_reintentar, findsOneWidget);
        expect(find.text('Documento de prueba'), findsNothing);
      } else if (resultado!.isEmpty) {
        expect(
          find.text('No hay evidencia disponible para esta consulta.'),
          findsOneWidget,
        );
      } else {
        expect(find.text(pruebaFragmento.texto), findsOneWidget);
        expect(find.text(pruebaFragmento.fuente.toString()), findsOneWidget);
      }
      repo.onBuscar = (_) async => [];
      await tester.enterText(_campo, 'segunda');
      await tester.tap(_buscar);
      await tester.pumpAndSettle();
      expect(repo.consultas, ['primera', 'segunda']);
      expect(find.text('Resultados para: segunda'), findsOneWidget);
      _disponible(tester);
    });
  }

  testWidgets('oculta evidencia anterior mientras espera una nueva consulta', (
    tester,
  ) async {
    final repo = FakeRepository();
    await _abrir(tester, repo);
    await tester.enterText(_campo, 'primera');
    await tester.tap(_buscar);
    await tester.pumpAndSettle();
    expect(find.text('Documento de prueba'), findsOneWidget);
    final pending = Completer<List<Fragmento>>();
    repo.onBuscar = (_) => pending.future;
    await tester.enterText(_campo, 'segunda');
    await tester.tap(_buscar);
    await tester.pump();
    _esperando(tester);
    expect(find.text('Resultados para: segunda'), findsOneWidget);
    expect(find.text('Resultados para: primera'), findsNothing);
    expect(find.text('Documento de prueba'), findsNothing);
    expect(find.text(pruebaFragmento.texto), findsNothing);
    pending.complete([]);
    await tester.pumpAndSettle();
    _disponible(tester);
    expect(find.text('Documento de prueba'), findsNothing);
  });

  testWidgets(
    'reintento restaura texto y usa la misma guarda que botón y Enter',
    (tester) async {
      final retry = Completer<List<Fragmento>>();
      final repo = FakeRepository()
        ..onBuscar = ((_) =>
            Future.error(const ConsultaFailure('No disponible')));
      await _abrir(tester, repo);
      await tester.enterText(_campo, 'original');
      await tester.tap(_buscar);
      await tester.pumpAndSettle();
      await tester.enterText(_campo, 'borrador diferente');
      final pulsar = tester.widget<FilledButton>(_reintentar).onPressed!;
      final buscar = tester.widget<FilledButton>(_buscar).onPressed!;
      final enviar = tester
          .widget<TextField>(find.byType(TextField))
          .onSubmitted!;
      repo.onBuscar = (_) => retry.future;
      await tester.tap(_reintentar);
      pulsar();
      buscar();
      enviar('borrador diferente');
      await tester.pump();
      _esperando(tester);
      expect(repo.consultas, ['original', 'original']);
      expect(tester.widget<TextFormField>(_campo).controller!.text, 'original');
      expect(find.text('Resultados para: original'), findsOneWidget);
      expect(find.text('Resultados para: borrador diferente'), findsNothing);
      retry.complete([pruebaFragmento]);
      await tester.pumpAndSettle();
      _disponible(tester);
      expect(find.text('Página 2'), findsOneWidget);
    },
  );

  for (final falla in [false, true]) {
    testWidgets('pantalla descartada ignora respuesta tardía, error=$falla', (
      tester,
    ) async {
      final anterior = Completer<List<Fragmento>>();
      final repo = FakeRepository()..onBuscar = ((_) => anterior.future);
      await _abrir(tester, repo);
      await tester.enterText(_campo, 'anterior');
      await tester.tap(_buscar);
      await tester.pump();
      await tester.pumpWidget(const SizedBox.shrink());
      final actual = Completer<List<Fragmento>>();
      final nuevo = FakeRepository()..onBuscar = ((_) => actual.future);
      await _abrir(tester, nuevo);
      await tester.enterText(_campo, 'actual');
      await tester.tap(_buscar);
      await tester.pump();
      if (falla) {
        anterior.completeError(const ConsultaFailure('error anterior'));
      } else {
        anterior.complete([pruebaFragmento]);
      }
      await tester.pump();
      expect(tester.takeException(), isNull);
      _esperando(tester);
      expect(find.text('Resultados para: actual'), findsOneWidget);
      expect(find.text('Documento de prueba'), findsNothing);
      expect(find.text('error anterior'), findsNothing);
      actual.complete([]);
      await tester.pumpAndSettle();
      _disponible(tester);
    });
  }

  for (final fallo in ['503', 'conexión', 'timeout']) {
    testWidgets(
      'HTTP $fallo conserva consulta y permite recuperación del cliente',
      (tester) async {
        final respuestas = [
          Completer<http.Response>(),
          Completer<http.Response>(),
        ];
        final consultas = <String>[];
        final client = MockClient((request) {
          expect(request.url.path, '/api/v1/documentos/buscar');
          consultas.add(request.url.queryParameters['q']!);
          return respuestas[consultas.length - 1].future;
        });
        addTearDown(client.close);
        final repo = HttpConsultaRepository(
          config: AppConfig('http://127.0.0.1:8000'),
          client: client,
        );
        await _abrir(tester, repo);
        await tester.enterText(_campo, 'original');
        await tester.tap(_buscar);
        await tester.pump();
        _esperando(tester);
        if (fallo == '503') {
          respuestas.first.complete(http.Response('no disponible', 503));
        } else if (fallo == 'conexión') {
          respuestas.first.completeError(http.ClientException('offline'));
        } else {
          // Reloj virtual: 14,999 s aún no agotan los 15 s de producción.
          await tester.pump(const Duration(seconds: 14, milliseconds: 999));
          _esperando(tester);
          await tester.pump(const Duration(milliseconds: 1));
        }
        await tester.pumpAndSettle();
        _disponible(tester);
        expect(_reintentar, findsOneWidget);
        expect(
          find.text(switch (fallo) {
            '503' => 'El servicio no está disponible. Inténtalo nuevamente.',
            'conexión' =>
              'No se pudo conectar con el servicio. Puedes reintentar.',
            _ => 'La solicitud tardó demasiado. Puedes reintentar.',
          }),
          findsOneWidget,
        );
        await tester.enterText(_campo, 'borrador');
        await tester.tap(_reintentar);
        await tester.pump();
        _esperando(tester);
        expect(consultas, ['original', 'original']);
        expect(
          tester.widget<TextFormField>(_campo).controller!.text,
          'original',
        );
        if (fallo == 'timeout') {
          // El transporte puede terminar después del timeout, durante el reintento.
          respuestas.first.complete(_respuesta('original'));
          await tester.pump();
          _esperando(tester);
          expect(find.text('Página 2'), findsNothing);
        }
        respuestas.last.complete(_respuesta('original'));
        await tester.pumpAndSettle();
        _disponible(tester);
        expect(find.text('Resultados para: original'), findsOneWidget);
        expect(find.text('Página 2'), findsOneWidget);
        final data = fixture()['resultados'] as List;
        expect(
          find.text((data.single as Map)['fuente_url'] as String),
          findsOneWidget,
        );
        expect(consultas, ['original', 'original']);
        expect(tester.takeException(), isNull);
      },
    );
  }
}

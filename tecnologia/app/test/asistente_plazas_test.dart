import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:willakuy_app/app.dart';
import 'package:willakuy_app/domain/asistente_plazas_repository.dart';
import 'package:willakuy_app/domain/consulta_repository.dart';
import 'package:willakuy_app/presentation/asistente_plazas_page.dart';

import 'fixtures.dart';

class _AsistenteDoble implements AsistentePlazasRepository {
  _AsistenteDoble(this.responder);

  final Future<RespuestaAsistentePlazas> Function(String) responder;
  final consultas = <String>[];

  @override
  Future<RespuestaAsistentePlazas> consultarPlazas(String consulta) {
    consultas.add(consulta);
    return responder(consulta);
  }
}

final _campo = find.byType(TextFormField);
Finder _boton(String texto) => find.ancestor(
  of: find.text(texto),
  matching: find.byWidgetPredicate((widget) => widget is FilledButton),
);

final _enviar = _boton('Consultar plazas');

Future<void> _montar(WidgetTester tester, _AsistenteDoble repo) async {
  tester.view.physicalSize = const Size(1000, 1000);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);
  await tester.pumpWidget(
    MaterialApp(home: Scaffold(body: AsistentePlazasPage(repository: repo))),
  );
}

Future<void> _consultar(WidgetTester tester, String consulta) async {
  await tester.enterText(_campo, consulta);
  await tester.tap(_enviar);
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('navega al asistente y vuelve a las vistas existentes', (
    tester,
  ) async {
    final repo = _AsistenteDoble((_) async => const AsistenteNoSoportada());
    await tester.pumpWidget(
      WillakuyApp(repository: FakeRepository(), asistente: repo),
    );
    await tester.pumpAndSettle();
    expect(find.text('Plazas'), findsOneWidget);
    expect(find.text('Documentos'), findsOneWidget);
    await tester.tap(find.text('Asistente'));
    await tester.pumpAndSettle();
    expect(find.text('Asistente de plazas'), findsOneWidget);
    expect(find.textContaining('¿Qué plazas vigentes hay?'), findsOneWidget);
    await tester.tap(find.text('Documentos'));
    await tester.pumpAndSettle();
    expect(find.text('Consulta los documentos'), findsOneWidget);
    expect(repo.consultas, isEmpty);
  });

  testWidgets('muestra datos SQL y fuente, luego vacío y fuera de alcance', (
    tester,
  ) async {
    final repo = _AsistenteDoble((consulta) async {
      return switch (consulta) {
        'plazas vigentes' => AsistenteListado(
          PaginaPlazas(total: 1, pagina: 1, tamano: 20, plazas: [pruebaPlaza]),
        ),
        'plazas vigentes en UGEL-DEMO-B' => const AsistenteListado(
          PaginaPlazas(total: 0, pagina: 1, tamano: 20, plazas: []),
        ),
        _ => const AsistenteNoSoportada(),
      };
    });
    await _montar(tester, repo);
    await _consultar(tester, ' plazas vigentes ');
    expect(repo.consultas, ['plazas vigentes']);
    expect(find.text('Plazas encontradas: 1 · Fuente: SQL'), findsOneWidget);
    expect(find.text('Estado: VIGENTE'), findsOneWidget);
    expect(find.text(pruebaPlaza.fuente.toString()), findsOneWidget);
    expect(find.text('Abrir fuente'), findsOneWidget);
    await _consultar(tester, 'plazas vigentes en UGEL-DEMO-B');
    expect(find.text('No hay plazas vigentes para esta consulta.'), findsOneWidget);
    expect(find.text('Abrir fuente'), findsNothing);
    await _consultar(tester, '¿Qué dice el PDF?');
    expect(find.textContaining('El asistente admite consultas'), findsOneWidget);
    expect(find.text('No hay plazas vigentes para esta consulta.'), findsNothing);
  });

  testWidgets('muestra detalle y catálogo según el resultado SQL', (tester) async {
    final repo = _AsistenteDoble(
      (consulta) async => consulta.startsWith('detalle')
          ? AsistenteDetalle(pruebaPlaza)
          : const AsistenteCatalogos(['UGEL-DEMO-A']),
    );
    await _montar(tester, repo);
    await _consultar(tester, 'detalle demo-001');
    expect(find.text('Código: DEMO-001'), findsOneWidget);
    expect(find.text('Abrir fuente'), findsOneWidget);
    await _consultar(tester, '¿Qué UGEL están disponibles?');
    expect(find.text('UGEL disponibles · Fuente: SQL'), findsOneWidget);
    expect(find.text('UGEL-DEMO-A'), findsOneWidget);
    expect(find.text('Abrir fuente'), findsNothing);
  });

  testWidgets('rechaza vacío y bloquea eventos duplicados mientras espera', (
    tester,
  ) async {
    final pendiente = Completer<RespuestaAsistentePlazas>();
    final repo = _AsistenteDoble((_) => pendiente.future);
    await _montar(tester, repo);
    await tester.tap(_enviar);
    await tester.pump();
    expect(find.text('Escribe una consulta.'), findsOneWidget);
    expect(repo.consultas, isEmpty);
    await tester.enterText(_campo, 'plazas vigentes');
    final boton = tester.widget<FilledButton>(_enviar).onPressed!;
    final editable = tester.widget<EditableText>(find.byType(EditableText));
    boton();
    editable.onSubmitted?.call('plazas vigentes');
    boton();
    await tester.pump();
    expect(repo.consultas, ['plazas vigentes']);
    expect(find.byType(CircularProgressIndicator), findsOneWidget);
    expect(tester.widget<FilledButton>(_enviar).onPressed, isNull);
    pendiente.complete(const AsistenteNoSoportada());
    await tester.pumpAndSettle();
  });

  testWidgets('reintenta una vez la consulta enviada y conserva el borrador', (
    tester,
  ) async {
    var intentos = 0;
    final pendiente = Completer<RespuestaAsistentePlazas>();
    final repo = _AsistenteDoble((_) {
      if (++intentos == 1) {
        throw const ConsultaFailure('El asistente no está disponible.');
      }
      return pendiente.future;
    });
    await _montar(tester, repo);
    await _consultar(tester, 'detalle demo-001');
    expect(find.text('El asistente no está disponible.'), findsOneWidget);
    expect(
      tester.widget<TextFormField>(_campo).controller?.text,
      'detalle demo-001',
    );
    await tester.enterText(_campo, 'otro borrador');
    final boton = _boton('Reintentar');
    final retry = tester.widget<FilledButton>(boton).onPressed!;
    retry();
    retry();
    await tester.pump();
    expect(repo.consultas, ['detalle demo-001', 'detalle demo-001']);
    pendiente.complete(AsistenteDetalle(pruebaPlaza));
    await tester.pumpAndSettle();
    expect(
      tester.widget<TextFormField>(_campo).controller?.text,
      'otro borrador',
    );
    expect(find.text('Código: DEMO-001'), findsOneWidget);
    expect(boton, findsNothing);
  });
}

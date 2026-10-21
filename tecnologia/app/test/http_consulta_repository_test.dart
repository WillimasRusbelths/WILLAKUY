import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:willakuy_app/core/app_config.dart';
import 'package:willakuy_app/data/http_consulta_repository.dart';
import 'package:willakuy_app/domain/consulta_repository.dart';

import 'fixtures.dart';

HttpConsultaRepository repository(MockClient client) => HttpConsultaRepository(
  config: AppConfig('https://api.example.org'),
  client: client,
);

http.Response jsonResponse(Object json) => http.Response(
  jsonEncode(json),
  200,
  headers: {'content-type': 'application/json; charset=utf-8'},
);

void main() {
  test('catálogo conserva las UGEL del contrato', () async {
    final repo = repository(
      MockClient((request) async {
        expect(request.url.path, '/api/v1/catalogos');
        return jsonResponse({
          'ugels': ['UGEL-DEMO-A', 'UGEL-DEMO-B'],
        });
      }),
    );
    expect(await repo.catalogos(), ['UGEL-DEMO-A', 'UGEL-DEMO-B']);
  });

  test(
    'listado envía filtro y página; conserva identidad, fuente y acentos',
    () async {
      final data = fixture();
      final plaza = Map<String, dynamic>.from(
        (data['plazas'] as List).first as Map,
      )..remove('publica');
      final repo = repository(
        MockClient((request) async {
          expect(request.url.path, '/api/v1/plazas');
          expect(request.url.queryParameters, {
            'ugel': 'UGEL-DEMO-A',
            'pagina': '2',
          });
          return jsonResponse({
            'total': 21,
            'pagina': 2,
            'tamano': 20,
            'plazas': [plaza],
          });
        }),
      );
      final result = await repo.plazas(ugel: 'UGEL-DEMO-A', pagina: 2);
      expect(result.total, 21);
      expect(result.plazas.single.id, 'demo-001');
      expect(result.plazas.single.institucion, contains('Institución'));
      expect(result.plazas.single.fuente.toString(), plaza['fuente_url']);
      expect(result.tieneSiguiente, isFalse);
    },
  );

  test(
    'detalle codifica ID y rechaza un registro distinto al solicitado',
    () async {
      final data =
          Map<String, dynamic>.from((fixture()['plazas'] as List).first as Map)
            ..remove('publica')
            ..['id'] = 'id/compuesto';
      final ids = <String>[];
      final repo = repository(
        MockClient((request) async {
          ids.add(request.url.pathSegments.last);
          return jsonResponse(data);
        }),
      );
      expect((await repo.detalle('id/compuesto')).id, 'id/compuesto');
      await expectLater(repo.detalle('otro'), throwsA(isA<ConsultaFailure>()));
      expect(ids, ['id/compuesto', 'otro']);
    },
  );

  test('búsqueda conserva texto, página, documento, hash y URL', () async {
    final data = fixture();
    final repo = repository(
      MockClient((request) async {
        expect(request.url.path, '/api/v1/documentos/buscar');
        expect(request.url.queryParameters, {
          'q': '¿Qué requisitos?',
          'limite': '5',
        });
        return jsonResponse({
          'consulta': '¿Qué requisitos?',
          'resultados': data['resultados'],
        });
      }),
    );
    final result = (await repo.buscar(' ¿Qué requisitos? ')).single;
    expect(result.pagina, 2);
    expect(result.documentoId, 'doc-demo-001');
    expect(result.version, (data['documento'] as Map)['version']);
    expect(result.texto, contains('formulario DEMO-A'));
    expect(result.fuente.scheme, 'https');
  });

  test(
    'no realiza llamadas con consulta vacía, extensa o límite inválido',
    () async {
      final repo = repository(
        MockClient((_) async => throw StateError('No debe solicitar')),
      );
      for (final q in ['', '   ', 'x' * 501]) {
        await expectLater(repo.buscar(q), throwsA(isA<ConsultaFailure>()));
      }
      await expectLater(
        repo.buscar('consulta', limite: 6),
        throwsA(isA<ConsultaFailure>()),
      );
      await expectLater(
        repo.plazas(pagina: 0),
        throwsA(isA<ConsultaFailure>()),
      );
    },
  );

  test(
    '404/422/503 son errores; nunca sustituyen la respuesta por fixtures',
    () async {
      for (final status in [404, 422, 503]) {
        final repo = repository(
          MockClient((_) async => http.Response('error', status)),
        );
        await expectLater(
          repo.detalle('demo-001'),
          throwsA(isA<ConsultaFailure>()),
        );
        await expectLater(
          repo.buscar('requisitos'),
          throwsA(isA<ConsultaFailure>()),
        );
      }
    },
  );

  test('fallo de conexión y JSON inválido son errores recuperables', () async {
    final offline = repository(
      MockClient((_) async => throw http.ClientException('offline')),
    );
    await expectLater(offline.catalogos(), throwsA(isA<ConsultaFailure>()));
    final invalid = repository(
      MockClient((_) async => http.Response('<html>error</html>', 200)),
    );
    await expectLater(invalid.catalogos(), throwsA(isA<ConsultaFailure>()));
    final incomplete = repository(
      MockClient((_) async => jsonResponse({'resultados': []})),
    );
    await expectLater(incomplete.buscar('q'), throwsA(isA<ConsultaFailure>()));
  });

  test('corpus vacío devuelve vacío; cita incompatible se rechaza', () async {
    var results = <dynamic>[];
    final repo = repository(
      MockClient(
        (_) async => jsonResponse({'consulta': 'q', 'resultados': results}),
      ),
    );
    expect(await repo.buscar('q'), isEmpty);
    final fragment = Map<String, dynamic>.from(
      (fixture()['resultados'] as List).first as Map,
    );
    for (final update in [
      <String, dynamic>{'pagina': 0},
      {'version': 'no-hash'},
      {'fuente_url': 'javascript:alert(1)'},
      {'puntuacion': 'alta'},
    ]) {
      results = [
        {...fragment, ...update},
      ];
      await expectLater(repo.buscar('q'), throwsA(isA<ConsultaFailure>()));
    }
  });
}

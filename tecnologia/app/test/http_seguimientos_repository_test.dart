import 'dart:async';
import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:willakuy_app/core/app_config.dart';
import 'package:willakuy_app/data/credencial_store.dart';
import 'package:willakuy_app/data/http_seguimientos_repository.dart';
import 'package:willakuy_app/domain/consulta_repository.dart';
import 'package:willakuy_app/domain/seguimientos_repository.dart';

class Memoria implements CredencialStore {
  String? token;
  int escrituras = 0, lecturas = 0;
  @override
  Future<String?> leer() async {
    lecturas++;
    return token;
  }

  @override
  Future<void> guardar(String v) async {
    token = v;
    escrituras++;
  }

  @override
  Future<void> borrar() async {
    token = null;
  }
}

Map<String, dynamic> pubJson([String id = 'demo']) => {
  'id': id,
  'titulo': 'Cronograma sintético',
  'tipo': 'Cronograma',
  'fecha_publicacion': '2026-11-28',
  'ugel': null,
  'fuente_url': 'https://example.org/fixtures/demo.pdf',
  'version': 'a' * 64,
};
Map<String, dynamic> segJson() => {
  'alcance': 'documento',
  'creado_en': '2026-11-28T15:00:00Z',
  'publicacion': pubJson(),
};
Map<String, dynamic> avisoJson({bool leido = false, int id = 1}) => {
  'id': id,
  'motivo': 'nueva_version',
  'version': 'b' * 64,
  'creado_en': '2026-11-28T16:00:00Z',
  'leido_en': leido ? '2026-11-28T17:00:00Z' : null,
  'relacionada_con': null,
  'publicacion': pubJson(),
};
Map<String, dynamic> paginaJson({int pagina = 1}) => {
  'items': [avisoJson()],
  'pagina': pagina,
  'tamano': 20,
  'total': 1,
  'pendientes': 1,
};
http.Response jsonResponse(Object v, [int status = 200]) => http.Response(
  jsonEncode(v),
  status,
  headers: {'content-type': 'application/json; charset=utf-8'},
);
void main() {
  HttpSeguimientosRepository repo(
    http.Client c, {
    Memoria? store,
    bool cookie = false,
    Duration? timeout,
  }) => HttpSeguimientosRepository(
    config: AppConfig('https://example.org'),
    client: c,
    store: store ?? Memoria(),
    cookie: cookie,
    timeout: timeout ?? const Duration(seconds: 15),
  );

  test(
    'Android: una instalación concurrente, guardado y Bearer solo en cabecera',
    () async {
      final store = Memoria();
      var registros = 0;
      final r = repo(
        MockClient((req) async {
          expect(req.url.query, isNot(contains('credencial')));
          expect(req.followRedirects, isFalse);
          if (req.method == 'POST') {
            registros++;
            expect(jsonDecode(req.body), {'transporte': 'cabecera'});
            return jsonResponse({
              'transporte': 'cabecera',
              'credencial': 'x' * 43,
            }, 201);
          }
          expect(req.headers['Authorization'], 'Bearer ${'x' * 43}');
          return jsonResponse(
            req.url.path.endsWith('avisos')
                ? paginaJson()
                : {
                    'items': [segJson()],
                  },
          );
        }),
        store: store,
      );
      await Future.wait<Object>([r.listar(), r.avisos(1)]);
      expect(registros, 1);
      expect(store.escrituras, 1);
      expect(store.lecturas, 1);
      expect(store.token, 'x' * 43);
    },
  );
  test('una nueva instancia conserva la identidad guardada', () async {
    final store = Memoria()..token = 'z' * 43;
    final r = repo(
      MockClient((req) async {
        expect(req.method, 'GET');
        expect(req.headers['Authorization'], 'Bearer ${'z' * 43}');
        return jsonResponse({'items': []});
      }),
      store: store,
    );
    expect(await r.listar(), isEmpty);
    expect(store.escrituras, 0);
  });
  test(
    'web usa cookie HttpOnly sin leer ni enviar Bearer; registra una sola vez ante 401',
    () async {
      var registrada = false, registros = 0;
      final r = repo(
        MockClient((req) async {
          expect(req.headers.containsKey('Authorization'), isFalse);
          if (req.method == 'POST') {
            registros++;
            await Future<void>.delayed(Duration.zero);
            expect(jsonDecode(req.body), {'transporte': 'cookie'});
            registrada = true;
            return jsonResponse({'transporte': 'cookie'}, 201);
          }
          if (!registrada) return jsonResponse({}, 401);
          return jsonResponse(
            req.url.path.endsWith('avisos') ? paginaJson() : {'items': []},
          );
        }),
        cookie: true,
      );
      await Future.wait<Object>([r.listar(), r.avisos(1)]);
      expect(registros, 1);
    },
  );
  test('401 persistente tiene un solo registro y no entra en bucle', () async {
    var registros = 0, lecturas = 0;
    final r = repo(
      MockClient((req) async {
        if (req.method == 'POST') {
          registros++;
          return jsonResponse({'transporte': 'cookie'}, 201);
        }
        lecturas++;
        return jsonResponse({}, 401);
      }),
      cookie: true,
    );
    await expectLater(r.listar(), throwsA(isA<ConsultaFailure>()));
    expect(registros, 1);
    expect(lecturas, 2);
  });
  test('PUT y DELETE idempotentes conservan ruta y alcance', () async {
    final store = Memoria()..token = 'z' * 43;
    final methods = <String>[];
    final r = repo(
      MockClient((req) async {
        expect(req.url.path, '/api/v1/seguimientos/documento/demo');
        methods.add(req.method);
        return req.method == 'PUT'
            ? jsonResponse(segJson(), methods.length == 1 ? 201 : 200)
            : http.Response('', 204);
      }),
      store: store,
    );
    await r.seguir('demo', AlcanceSeguimiento.documento);
    await r.seguir('demo', AlcanceSeguimiento.documento);
    await r.dejarDeSeguir('demo', AlcanceSeguimiento.documento);
    await r.dejarDeSeguir('demo', AlcanceSeguimiento.documento);
    expect(methods, ['PUT', 'PUT', 'DELETE', 'DELETE']);
  });
  test(
    'lectura y versión del evento se distinguen de la ficha actual',
    () async {
      final r = repo(
        MockClient((req) async {
          expect(req.url.path, '/api/v1/avisos/1/lectura');
          expect(req.method, 'PUT');
          return jsonResponse(avisoJson(leido: true));
        }),
        store: Memoria()..token = 'z' * 43,
      );
      final a = await r.leer(1);
      expect(a.pendiente, false);
      expect(a.version, 'b' * 64);
      expect(a.publicacion.version, 'a' * 64);
    },
  );
  test('IDs bigint no se restringen al rango de una página', () async {
    const id = 2147483648;
    final r = repo(
      MockClient((req) async {
        expect(req.url.path, '/api/v1/avisos/$id/lectura');
        return jsonResponse(avisoJson(leido: true, id: id));
      }),
      store: Memoria()..token = 'z' * 43,
    );
    expect((await r.leer(id)).id, id);
  });

  test('página vacía fuera del rango conserva total y pendientes', () async {
    final r = repo(
      MockClient((req) async {
        expect(req.url.queryParameters, {'pagina': '2'});
        return jsonResponse({...paginaJson(pagina: 2), 'items': []});
      }),
      store: Memoria()..token = 'z' * 43,
    );
    expect((await r.avisos(2)).items, isEmpty);
  });
  for (final status in [404, 422, 503]) {
    test(
      'HTTP $status no repite una mutación ni registra otra instalación',
      () async {
        var n = 0;
        final r = repo(
          MockClient((req) async {
            n++;
            return jsonResponse({}, status);
          }),
          store: Memoria()..token = 'z' * 43,
        );
        await expectLater(
          r.seguir('demo', AlcanceSeguimiento.documento),
          throwsA(isA<ConsultaFailure>()),
        );
        expect(n, 1);
      },
    );
  }
  test('timeout conserva la identidad y no reenvía automáticamente', () async {
    var n = 0;
    final pending = Completer<http.Response>();
    final r = repo(
      MockClient((req) {
        n++;
        return pending.future;
      }),
      store: Memoria()..token = 'z' * 43,
      timeout: const Duration(milliseconds: 1),
    );
    await expectLater(r.listar(), throwsA(isA<ConsultaFailure>()));
    expect(n, 1);
    pending.complete(jsonResponse({'items': []}));
  });
  for (final invalid in [
    {...paginaJson(), 'pagina': 2},
    {...paginaJson(), 'pendientes': 2},
    {
      ...paginaJson(),
      'items': [avisoJson(), avisoJson()],
    },
    {
      ...paginaJson(),
      'items': [
        {...avisoJson(), 'version': 'inventada'},
      ],
    },
    {
      ...paginaJson(),
      'items': [
        {
          ...avisoJson(),
          'publicacion': {...pubJson(), 'fuente_url': 'javascript:alert(1)'},
        },
      ],
    },
    {
      ...paginaJson(),
      'items': [
        {...avisoJson(), 'motivo': 'inventado'},
      ],
    },
  ]) {
    test('rechaza página o procedencia inválida ${invalid.hashCode}', () async {
      final r = repo(
        MockClient((req) async => jsonResponse(invalid)),
        store: Memoria()..token = 'z' * 43,
      );
      await expectLater(r.avisos(1), throwsA(isA<ConsultaFailure>()));
    });
  }
  test(
    'el almacenamiento que falla no envía credenciales en texto ni crea una instalación',
    () async {
      var n = 0;
      final r = HttpSeguimientosRepository(
        config: AppConfig('https://example.org'),
        client: MockClient((req) async {
          n++;
          return jsonResponse({});
        }),
        cookie: false,
        store: _StoreFallido(),
      );
      await expectLater(r.listar(), throwsA(isA<ConsultaFailure>()));
      expect(n, 0);
    },
  );
}

class _StoreFallido extends Memoria {
  @override
  Future<String?> leer() async => throw Exception('fallo de almacén');
}

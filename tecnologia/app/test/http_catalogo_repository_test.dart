import 'dart:async';
import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:willakuy_app/core/app_config.dart';
import 'package:willakuy_app/data/http_catalogo_repository.dart';
import 'package:willakuy_app/domain/catalogo_repository.dart';
import 'package:willakuy_app/domain/consulta_repository.dart';

Map<String, dynamic> resumen([String id = 'pub-demo']) => {
  'id': id,
  'titulo': 'Resolución sintética',
  'tipo': 'Resolución',
  'fecha_publicacion': '2027-01-04',
  'ugel': null,
  'fuente_url': 'https://example.org/$id.pdf',
  'version': 'b' * 64,
};
Map<String, dynamic> pagina() => {
  'items': [resumen()],
  'pagina': 1,
  'tamano': 20,
  'total': 1,
};
Map<String, dynamic> ficha() => {
  ...resumen(),
  'relacionadas': [resumen('pub-errata')],
};
http.Response respuesta(Object? v, [int status = 200]) => http.Response(
  jsonEncode(v),
  status,
  headers: {'content-type': 'application/json; charset=utf-8'},
);
HttpCatalogoRepository repo(Future<http.Response> Function(http.Request) f) =>
    HttpCatalogoRepository(
      config: AppConfig('https://api.example.org'),
      client: MockClient(f),
      timeout: const Duration(milliseconds: 50),
    );
void main() {
  test('filtros AND, texto recortado y omisión del vacío', () async {
    final requests = <Uri>[];
    final r = repo((req) async {
      requests.add(req.url);
      return respuesta(pagina());
    });
    final p = await r.listar(
      const FiltroCatalogo(
        texto: ' N.º DEMO-014 ',
        tipo: 'Resolución',
        anio: 2027,
        ugel: 'UGEL A & B',
      ),
    );
    expect(requests.single.path, '/api/v1/publicaciones');
    expect(requests.single.queryParameters, {
      'q': 'N.º DEMO-014',
      'tipo': 'Resolución',
      'anio': '2027',
      'ugel': 'UGEL A & B',
      'pagina': '1',
    });
    expect(p.items.single.ugel, isNull);
    await r.listar(const FiltroCatalogo(texto: '  '));
    expect(requests.last.queryParameters, {'pagina': '1'});
  });
  test('opciones y resolución histórica usan las rutas del contrato', () async {
    final requests = <Uri>[];
    final r = repo((req) async {
      requests.add(req.url);
      return respuesta(
        req.url.path.endsWith('opciones')
            ? {
                'tipos': ['Fe de erratas'],
                'anios': [2027],
                'ugels': ['UGEL A'],
              }
            : ficha(),
      );
    });
    expect((await r.opciones()).tipos, ['Fe de erratas']);
    expect(requests.last.path, '/api/v1/publicaciones/opciones');
    expect((await r.detalle('pub-demo')).relacionadas.single.id, 'pub-errata');
    final h = await r.desdeDocumento('doc distinto/ñ & ?', 'a' * 64);
    expect(requests.last.path, '/api/v1/publicaciones/desde-documento');
    expect(requests.last.queryParameters, {
      'documento_id': 'doc distinto/ñ & ?',
      'version': 'a' * 64,
    });
    expect(h.id, 'pub-demo');
    expect(h.version, 'b' * 64);
  });
  test('página fuera de rango y opciones vacías son estados válidos', () async {
    final p = await repo(
      (_) async =>
          respuesta({'items': [], 'pagina': 3, 'tamano': 20, 'total': 21}),
    ).listar(const FiltroCatalogo(pagina: 3));
    expect(p.pagina, 3);
    expect(p.total, 21);
    expect(p.items, isEmpty);
    expect(p.tieneSiguiente, isFalse);
    expect(
      (await repo(
        (_) async => respuesta({'tipos': [], 'anios': [], 'ugels': []}),
      ).opciones()).tipos,
      isEmpty,
    );
  });
  for (final status in [404, 422, 503]) {
    test(
      'error HTTP $status conserva correlación sin revelar mensajes internos',
      () async {
        final code = {
          404: 'NO_ENCONTRADO',
          422: 'ENTRADA_INVALIDA',
          503: 'SERVICIO_NO_DISPONIBLE',
        }[status]!;
        final r = repo(
          (_) async => http.Response(
            jsonEncode({
              'codigo': code,
              'mensaje': 'detalle interno secreto',
              'id_solicitud': 'req-demo',
            }),
            status,
            headers: {'x-request-id': 'req-demo'},
          ),
        );
        await expectLater(
          r.detalle('pub-demo'),
          throwsA(
            isA<CatalogoFailure>()
                .having((e) => e.codigo, 'codigo', code)
                .having((e) => e.idSolicitud, 'id', 'req-demo')
                .having((e) => e.mensaje.contains('secreto'), 'seguro', false),
          ),
        );
      },
    );
  }
  test('validación local no dispara HTTP', () async {
    var calls = 0;
    final r = repo((_) async {
      calls++;
      return respuesta(pagina());
    });
    for (final f in [
      FiltroCatalogo(texto: 'a' * 201),
      const FiltroCatalogo(pagina: 0),
      const FiltroCatalogo(pagina: 2147483648),
      const FiltroCatalogo(anio: 1899),
      const FiltroCatalogo(tipo: ''),
      const FiltroCatalogo(ugel: ' '),
    ]) {
      await expectLater(r.listar(f), throwsA(isA<ConsultaFailure>()));
    }
    for (final id in [
      'opciones',
      'desde-documento',
      '../secreto',
      '',
      'a' * 81,
    ]) {
      await expectLater(r.detalle(id), throwsA(isA<ConsultaFailure>()));
    }
    await expectLater(
      r.desdeDocumento('doc', 'X' * 64),
      throwsA(isA<ConsultaFailure>()),
    );
    expect(calls, 0);
  });
  final mutations = <String, void Function(Map<String, dynamic>)>{
    'fecha inexistente': (m) => m['fecha_publicacion'] = '2027-02-30',
    'hash inválido': (m) => m['version'] = 'a',
    'credenciales': (m) =>
        m['fuente_url'] = 'https://user:pass@example.org/a.pdf',
    'javascript': (m) => m['fuente_url'] = 'javascript:alert(1)',
    'barra inversa': (m) => m['fuente_url'] = 'https://example.org/\\secret',
    'ID reservado': (m) => m['id'] = 'opciones',
    'tipo vacío': (m) => m['tipo'] = ' ',
    'campo extra': (m) => m['privado'] = true,
    'relación anidada': (m) =>
        (m['relacionadas'] as List).first['relacionadas'] = [],
    'relación duplicada': (m) =>
        (m['relacionadas'] as List).add(resumen('pub-errata')),
    'otra ficha': (m) => m['id'] = 'otra',
  };
  for (final e in mutations.entries) {
    test('rechaza ficha con ${e.key}', () async {
      final m = ficha();
      e.value(m);
      await expectLater(
        repo((_) async => respuesta(m)).detalle('pub-demo'),
        throwsA(isA<ConsultaFailure>()),
      );
    });
  }
  test('rechaza paginación incoherente y opciones duplicadas', () async {
    for (final m in [
      {...pagina(), 'pagina': 2},
      {...pagina(), 'tamano': 21},
      {...pagina(), 'total': -1},
      {
        ...pagina(),
        'items': [resumen(), resumen()],
      },
      {...pagina(), 'items': null},
    ]) {
      await expectLater(
        repo((_) async => respuesta(m)).listar(const FiltroCatalogo()),
        throwsA(isA<ConsultaFailure>()),
      );
    }
    for (final m in [
      {
        'tipos': ['A', 'A'],
        'anios': [],
        'ugels': [],
      },
      {
        'tipos': [],
        'anios': [1800],
        'ugels': [],
      },
    ]) {
      await expectLater(
        repo((_) async => respuesta(m)).opciones(),
        throwsA(isA<ConsultaFailure>()),
      );
    }
  });
  test(
    'JSON, red, timeout y error inesperado permiten recuperación sin datos falsos',
    () async {
      for (final f in <Future<http.Response> Function(http.Request)>[
        (r) async => http.Response('<html>', 200),
        (r) async => throw http.ClientException('secreto'),
        (r) async => http.Response('secreto', 500),
        (r) => Completer<http.Response>().future,
      ]) {
        await expectLater(
          repo(f).opciones(),
          throwsA(
            isA<ConsultaFailure>().having(
              (e) => e.mensaje.contains('secreto'),
              'sin detalle',
              false,
            ),
          ),
        );
      }
    },
  );
}


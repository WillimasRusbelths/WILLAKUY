import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:willakuy_app/core/app_config.dart';
import 'package:willakuy_app/data/http_consulta_repository.dart';
import 'package:willakuy_app/domain/asistente_plazas_repository.dart';
import 'package:willakuy_app/domain/consulta_repository.dart';

import 'fixtures.dart';

const _consulta = '¿Qué plazas vigentes hay?';

HttpConsultaRepository _repositorio(
  Future<http.Response> Function(http.Request) atender,
) => HttpConsultaRepository(
  config: AppConfig('https://api.example.org'),
  client: MockClient(atender),
);

http.Response _json(Map<String, dynamic> cuerpo, {int status = 200}) =>
    http.Response.bytes(utf8.encode(jsonEncode(cuerpo)), status);

Map<String, dynamic> _resultado(String operacion, Object datos) => {
  'consulta': _consulta,
  'estado': 'resultado',
  'operacion': operacion,
  'origen': 'SQL',
  'datos': datos,
};

Map<String, dynamic> _plaza() =>
    Map<String, dynamic>.from((fixture()['plazas'] as List).first as Map)
      ..remove('publica');

void main() {
  test('POST envía solo la consulta y conserva datos y fuente SQL', () async {
    final plaza = _plaza();
    final repo = _repositorio((request) async {
      expect(request.method, 'POST');
      expect(
        request.url.toString(),
        'https://api.example.org/api/v1/asistente/plazas',
      );
      expect(request.headers['content-type'], startsWith('application/json'));
      expect(jsonDecode(utf8.decode(request.bodyBytes)), {'consulta': _consulta});
      return _json(
        _resultado('listar', {
          'total': 1,
          'pagina': 1,
          'tamano': 20,
          'plazas': [plaza],
        }),
      );
    });
    final resultado =
        await repo.consultarPlazas('  $_consulta  ') as AsistenteListado;
    expect(resultado.pagina.total, 1);
    expect(resultado.pagina.plazas.single.id, 'demo-001');
    expect(resultado.pagina.plazas.single.fuente.toString(), plaza['fuente_url']);
  });

  test('distingue catálogo, detalle, listado vacío y no soportada', () async {
    final respuestas = [
      _resultado('catalogos', {'ugels': ['UGEL-DEMO-A']}),
      _resultado('detalle', _plaza()),
      _resultado('listar', {'total': 0, 'pagina': 1, 'tamano': 20, 'plazas': []}),
      {'consulta': _consulta, 'estado': 'no_soportada'},
    ].iterator;
    final repo = _repositorio((_) async {
      expect(respuestas.moveNext(), isTrue);
      return _json(respuestas.current);
    });
    final catalogos = await repo.consultarPlazas(_consulta) as AsistenteCatalogos;
    expect(catalogos.ugels, ['UGEL-DEMO-A']);
    final detalle = await repo.consultarPlazas(_consulta) as AsistenteDetalle;
    expect(detalle.plaza.id, 'demo-001');
    final listado = await repo.consultarPlazas(_consulta) as AsistenteListado;
    expect(listado.pagina.plazas, isEmpty);
    expect(await repo.consultarPlazas(_consulta), isA<AsistenteNoSoportada>());
  });

  test('rechaza respuestas ajenas, mal formadas o con enlaces inseguros', () async {
    final casos = [
      {..._resultado('detalle', _plaza()), 'consulta': 'otra consulta'},
      {..._resultado('detalle', _plaza()), 'origen': 'LLM'},
      _resultado('desconocida', {}),
      _resultado('detalle', _plaza()..['fuente_url'] = 'javascript:alert(1)'),
      {'consulta': _consulta, 'estado': 'no_soportada', 'datos': {}},
    ];
    for (final caso in casos) {
      final repo = _repositorio((_) async => _json(caso));
      await expectLater(
        repo.consultarPlazas(_consulta),
        throwsA(isA<ConsultaFailure>()),
      );
    }
  });

  test('distingue error de plaza, ruta ausente y fallos recuperables', () async {
    final casos = [
      (404, {'codigo': 'NO_ENCONTRADO'}, 'La plaza no está disponible.'),
      (404, {'detail': 'Not Found'}, 'El asistente de plazas no está disponible.'),
      (422, {}, 'Revisa la consulta'),
      (503, {}, 'El asistente de plazas no está disponible'),
      (504, {}, 'La consulta de plazas tardó demasiado'),
      (500, {}, 'No se pudo completar la consulta de plazas'),
    ];
    for (final (status, cuerpo, mensaje) in casos) {
      final repo = _repositorio(
        (_) async => _json(Map<String, dynamic>.from(cuerpo), status: status),
      );
      await expectLater(
        repo.consultarPlazas(_consulta),
        throwsA(
          isA<ConsultaFailure>().having(
            (error) => error.mensaje,
            'mensaje',
            startsWith(mensaje),
          ),
        ),
      );
    }
  });

  test('valida longitud sin invocar HTTP y trata conexión caída', () async {
    var llamadas = 0;
    final repo = _repositorio((_) async {
      llamadas++;
      throw http.ClientException('detalle interno');
    });
    for (final consulta in ['  ', 'a' * 501]) {
      await expectLater(
        repo.consultarPlazas(consulta),
        throwsA(isA<ConsultaFailure>()),
      );
    }
    expect(llamadas, 0);
    await expectLater(
      repo.consultarPlazas(_consulta),
      throwsA(
        isA<ConsultaFailure>().having(
          (error) => error.mensaje,
          'mensaje',
          contains('No se pudo conectar'),
        ),
      ),
    );
    expect(llamadas, 1);
  });
}

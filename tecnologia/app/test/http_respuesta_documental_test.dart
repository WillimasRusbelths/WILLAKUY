import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:willakuy_app/core/app_config.dart';
import 'package:willakuy_app/data/http_consulta_repository.dart';
import 'package:willakuy_app/domain/consulta_repository.dart';
import 'package:willakuy_app/domain/respuesta_documental.dart';

import 'respuesta_documental_fixtures.dart';

HttpConsultaRepository _repo(MockClient client) {
  addTearDown(client.close);
  return HttpConsultaRepository(
    config: AppConfig('https://api.example.org'),
    client: client,
  );
}

Map<String, dynamic> _afirmacion(Map<String, dynamic> body) =>
    (body['afirmaciones'] as List).first as Map<String, dynamic>;

Map<String, dynamic> _fuente(Map<String, dynamic> body) =>
    (body['fuentes'] as List).first as Map<String, dynamic>;

void main() {
  test('POST J1 envía JSON UTF-8 y conserva los datos de la cita', () async {
    final body = ejemploRespuesta(200, 'respondida');
    final q = body['consulta'] as String;
    final repo = _repo(
      MockClient((request) async {
        expect(request.method, 'POST');
        expect(request.url.path, '/api/v1/documentos/responder');
        expect(request.url.hasQuery, isFalse);
        expect(request.headers['accept'], 'application/json');
        expect(request.headers['content-type'], startsWith('application/json'));
        expect(jsonDecode(utf8.decode(request.bodyBytes)), {'consulta': q});
        return respuestaHttp(200, body);
      }),
    );
    final datos = await repo.responder('\u0085 $q \u001f');
    expect(datos.consulta, q);
    expect(datos.estado, EstadoRespuestaDocumental.respondida);
    expect(datos.afirmaciones.single.texto, _afirmacion(body)['texto']);
    final fuente = datos.fuentes[datos.afirmaciones.single.citas.single]!;
    expect(fuente.citaId, _fuente(body)['cita_id']);
    expect(fuente.documentoId, _fuente(body)['documento_id']);
    expect(fuente.titulo, _fuente(body)['titulo']);
    expect(fuente.pagina, _fuente(body)['pagina']);
    expect(fuente.version, _fuente(body)['version']);
    expect(fuente.texto, _fuente(body)['texto']);
    expect(fuente.fuente.toString(), _fuente(body)['fuente_url']);
  });

  test('abstención y límite de 500 puntos Unicode tras normalizar', () async {
    final q = '😀' * 500;
    var llamadas = 0;
    final repo = _repo(
      MockClient((request) async {
        llamadas++;
        expect(jsonDecode(utf8.decode(request.bodyBytes)), {'consulta': q});
        return respuestaHttp(200, {
          ...ejemploRespuesta(200, 'sin_evidencia'),
          'consulta': q,
        });
      }),
    );
    final datos = await repo.responder('  $q  ');
    expect(datos.estado, EstadoRespuestaDocumental.sinEvidencia);
    expect(datos.afirmaciones, isEmpty);
    expect(datos.fuentes, isEmpty);
    for (final invalida in ['', '\u0085 \t', '😀' * 501]) {
      await expectLater(
        repo.responder(invalida),
        throwsA(isA<ConsultaFailure>()),
      );
    }
    expect(llamadas, 1);
  });

  final invalidas = <String, void Function(Map<String, dynamic>)>{
    'eco distinto': (b) => b['consulta'] = 'otra pregunta',
    'estado desconocido': (b) => b['estado'] = 'error',
    'abstención con contenido': (b) => b['estado'] = 'sin_evidencia',
    'respuesta sin afirmaciones': (b) => b['afirmaciones'] = [],
    'demasiadas afirmaciones': (b) =>
        b['afirmaciones'] = List.filled(4, _afirmacion(b)),
    'texto vacío': (b) => _afirmacion(b)['texto'] = ' \u0085 ',
    'texto demasiado largo': (b) => _afirmacion(b)['texto'] = '😀' * 401,
    'afirmación sin cita': (b) => _afirmacion(b)['citas'] = [],
    'referencia inexistente': (b) => _afirmacion(b)['citas'] = ['F2'],
    'referencia duplicada': (b) => _afirmacion(b)['citas'] = ['F1', 'F1'],
    'fuente extra sin cita': (b) =>
        (b['fuentes'] as List).add({..._fuente(b), 'cita_id': 'F2'}),
    'ID de fuente duplicado': (b) =>
        (b['fuentes'] as List).add({..._fuente(b)}),
    'ID fuera del rango': (b) {
      _afirmacion(b)['citas'] = ['F6'];
      _fuente(b)['cita_id'] = 'F6';
    },
    'página inválida': (b) => _fuente(b)['pagina'] = 0,
    'hash inválido': (b) => _fuente(b)['version'] = 'a' * 63,
    'enlace ejecutable': (b) =>
        _fuente(b)['fuente_url'] = 'javascript:alert(1)',
    'URL con credenciales': (b) =>
        _fuente(b)['fuente_url'] = 'https://usuario@example.org/fuente.pdf',
    'URL sin host': (b) => _fuente(b)['fuente_url'] = 'https:///fuente.pdf',
    'URL con espacios': (b) =>
        _fuente(b)['fuente_url'] = 'https://example.org/fuente 1.pdf',
    'campo inesperado': (b) => _fuente(b)['puntuacion'] = 1.0,
  };
  for (final entry in invalidas.entries) {
    final nombre = entry.key;
    test('rechaza $nombre sin mostrar respuesta parcial', () async {
      final body = ejemploRespuesta(200, 'respondida');
      final q = body['consulta'] as String;
      entry.value(body);
      final repo = _repo(MockClient((_) async => respuestaHttp(200, body)));
      await expectLater(
        repo.responder(q),
        throwsA(
          isA<ConsultaFailure>().having(
            (error) => error.mensaje,
            'mensaje seguro',
            'El servicio devolvió una respuesta no válida.',
          ),
        ),
      );
    });
  }

  for (final (status, caso, codigo) in [
    (422, 'entrada_invalida', CodigoFalloRespuesta.entradaInvalida),
    (429, 'sin_fuentes', CodigoFalloRespuesta.generacionOcupada),
    (503, 'con_fuentes', CodigoFalloRespuesta.generacionNoDisponible),
    (504, 'con_fuentes', CodigoFalloRespuesta.generacionAgotada),
  ]) {
    test('HTTP $status conserva código y solo fuentes válidas', () async {
      final body = ejemploRespuesta(status, caso);
      body['mensaje'] = 'detalle interno que no debe llegar a la interfaz';
      final repo = _repo(MockClient((_) async => respuestaHttp(status, body)));
      await expectLater(
        repo.responder('consulta'),
        throwsA(
          isA<RespuestaFailure>()
              .having((e) => e.codigo, 'código', codigo)
              .having((e) => e.idSolicitud, 'solicitud', body['id_solicitud'])
              .having((e) => e.fuentes.length, 'fuentes', status >= 503 ? 1 : 0)
              .having((e) => e.mensaje, 'mensaje', isNot(contains('interno'))),
        ),
      );
    });
  }

  test('503 mal formado rechaza todo el mapa de fuentes', () async {
    final body = ejemploRespuesta(503, 'con_fuentes');
    (body['fuentes'] as List).add({
      ..._fuente(body),
      'cita_id': 'F2',
      'fuente_url': 'https://usuario@example.org/fuente.pdf',
    });
    final repo = _repo(MockClient((_) async => respuestaHttp(503, body)));
    await expectLater(
      repo.responder('consulta'),
      throwsA(allOf(isA<ConsultaFailure>(), isNot(isA<RespuestaFailure>()))),
    );
  });

  test('el JSON mal formado y la conexión son recuperables', () async {
    final invalid = _repo(
      MockClient((_) async => http.Response('<html>error</html>', 200)),
    );
    final offline = _repo(
      MockClient((_) async => throw http.ClientException('offline')),
    );
    await expectLater(
      invalid.responder('consulta'),
      throwsA(isA<ConsultaFailure>()),
    );
    await expectLater(
      offline.responder('consulta'),
      throwsA(isA<ConsultaFailure>()),
    );
  });
}

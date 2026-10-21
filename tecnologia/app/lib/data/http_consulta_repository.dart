import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import '../core/app_config.dart';
import '../domain/consulta_repository.dart';

class HttpConsultaRepository implements ConsultaRepository {
  HttpConsultaRepository({
    required AppConfig config,
    required http.Client client,
  }) : _baseUrl = config.apiBaseUrl,
       _client = client;

  final Uri _baseUrl;
  final http.Client _client;

  Future<Map<String, dynamic>> _get(
    List<String> path, [
    Map<String, String>? query,
  ]) async {
    final uri = _baseUrl.replace(
      pathSegments: ['api', 'v1', ...path],
      queryParameters: query,
    );
    try {
      final response = await _client
          .get(uri, headers: {'Accept': 'application/json'})
          .timeout(const Duration(seconds: 15));
      if (response.statusCode != 200) {
        throw ConsultaFailure(switch (response.statusCode) {
          404 => 'La plaza no está disponible.',
          422 => 'Revisa los filtros o la consulta e inténtalo nuevamente.',
          503 => 'El servicio no está disponible. Inténtalo nuevamente.',
          _ => 'No se pudo completar la solicitud. Inténtalo nuevamente.',
        });
      }
      final body = jsonDecode(utf8.decode(response.bodyBytes));
      if (body is! Map<String, dynamic>) throw const FormatException();
      return body;
    } on TimeoutException {
      throw const ConsultaFailure(
        'La solicitud tardó demasiado. Puedes reintentar.',
      );
    } on http.ClientException {
      throw const ConsultaFailure(
        'No se pudo conectar con el servicio. Puedes reintentar.',
      );
    } on FormatException {
      throw const ConsultaFailure(
        'El servicio devolvió una respuesta no válida.',
      );
    }
  }

  T _decode<T>(T Function() decode) {
    try {
      return decode();
    } on FormatException {
      throw const ConsultaFailure(
        'El servicio devolvió una respuesta no válida.',
      );
    } on TypeError {
      throw const ConsultaFailure(
        'El servicio devolvió una respuesta no válida.',
      );
    }
  }

  static String _string(Map<String, dynamic> json, String key) {
    final value = json[key];
    if (value is! String) throw const FormatException();
    return value;
  }

  static int _int(Map<String, dynamic> json, String key, {int minimum = 0}) {
    final value = json[key];
    if (value is! int || value < minimum) throw const FormatException();
    return value;
  }

  static Uri _source(Map<String, dynamic> json) {
    final uri = Uri.tryParse(_string(json, 'fuente_url'));
    if (uri == null ||
        uri.host.isEmpty ||
        uri.userInfo.isNotEmpty ||
        !{'http', 'https'}.contains(uri.scheme)) {
      throw const FormatException();
    }
    return uri;
  }

  static Plaza _plaza(Map<String, dynamic> json) {
    final estado = _string(json, 'estado');
    final id = _string(json, 'id');
    if (id.isEmpty || !{'VIGENTE', 'VENCIDA', 'CERRADA'}.contains(estado)) {
      throw const FormatException();
    }
    return Plaza(
      id: id,
      codigo: _string(json, 'codigo'),
      institucion: _string(json, 'institucion'),
      ugel: _string(json, 'ugel'),
      cargo: _string(json, 'cargo'),
      fechaPublicacion: _string(json, 'fecha_publicacion'),
      fechaCierre: _string(json, 'fecha_cierre'),
      estado: estado,
      fuente: _source(json),
    );
  }

  @override
  Future<List<String>> catalogos() async {
    final json = await _get(['catalogos']);
    return _decode(
      () => (json['ugels'] as List<dynamic>).map((v) => v as String).toList(),
    );
  }

  @override
  Future<PaginaPlazas> plazas({String? ugel, int pagina = 1}) async {
    if (pagina < 1) {
      throw const ConsultaFailure('La página debe ser mayor que cero.');
    }
    final query = {'pagina': '$pagina'};
    if (ugel != null) {
      query['ugel'] = ugel;
    }
    final json = await _get(['plazas'], query);
    return _decode(() {
      final plazas = (json['plazas'] as List<dynamic>)
          .map((v) => _plaza(v as Map<String, dynamic>))
          .toList();
      final tamano = _int(json, 'tamano', minimum: 1);
      final actual = _int(json, 'pagina', minimum: 1);
      if (tamano != 20 || actual != pagina || plazas.length > tamano) {
        throw const FormatException();
      }
      return PaginaPlazas(
        total: _int(json, 'total'),
        pagina: actual,
        tamano: tamano,
        plazas: plazas,
      );
    });
  }

  @override
  Future<Plaza> detalle(String id) async {
    final json = await _get(['plazas', id]);
    return _decode(() {
      final plaza = _plaza(json);
      if (plaza.id != id) throw const FormatException();
      return plaza;
    });
  }

  @override
  Future<List<Fragmento>> buscar(String consulta, {int limite = 5}) async {
    final q = consulta.trim();
    if (q.isEmpty || consulta.runes.length > 500 || limite < 1 || limite > 5) {
      throw const ConsultaFailure(
        'Escribe una consulta de 1 a 500 caracteres.',
      );
    }
    final json = await _get(
      ['documentos', 'buscar'],
      {'q': q, 'limite': '$limite'},
    );
    return _decode(() {
      if (_string(json, 'consulta') != q) throw const FormatException();
      final values = json['resultados'] as List<dynamic>;
      if (values.length > limite) throw const FormatException();
      return values.map((value) {
        final item = value as Map<String, dynamic>;
        final version = _string(item, 'version');
        final score = item['puntuacion'];
        if (!RegExp(r'^[a-f0-9]{64}$').hasMatch(version) ||
            score is! num ||
            !score.isFinite) {
          throw const FormatException();
        }
        return Fragmento(
          documentoId: _string(item, 'documento_id'),
          titulo: _string(item, 'titulo'),
          version: version,
          pagina: _int(item, 'pagina', minimum: 1),
          texto: _string(item, 'texto'),
          fuente: _source(item),
          puntuacion: score.toDouble(),
        );
      }).toList();
    });
  }
}

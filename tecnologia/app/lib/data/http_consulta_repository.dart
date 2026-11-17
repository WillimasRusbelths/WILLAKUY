import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import '../core/app_config.dart';
import '../domain/asistente_plazas_repository.dart';
import '../domain/consulta_repository.dart';
import '../domain/respuesta_documental.dart';

class HttpConsultaRepository
    implements ConsultaRepository, AsistentePlazasRepository {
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
  ]) {
    final uri = _baseUrl.replace(
      pathSegments: ['api', 'v1', ...path],
      queryParameters: query,
    );
    return _solicitar(
      () => _client.get(uri, headers: {'Accept': 'application/json'}),
      (response) => switch (response.statusCode) {
        404 => 'La plaza no está disponible.',
        422 => 'Revisa los filtros o la consulta e inténtalo nuevamente.',
        503 => 'El servicio no está disponible. Inténtalo nuevamente.',
        _ => 'No se pudo completar la solicitud. Inténtalo nuevamente.',
      },
    );
  }

  Future<Map<String, dynamic>> _solicitar(
    Future<http.Response> Function() enviar,
    String Function(http.Response) error,
  ) async {
    try {
      final response = await enviar().timeout(const Duration(seconds: 15));
      if (response.statusCode != 200) {
        throw ConsultaFailure(error(response));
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

  static List<String> _catalogos(Map<String, dynamic> json) =>
      (json['ugels'] as List<dynamic>).map((value) => value as String).toList();

  static PaginaPlazas _paginaPlazas(
    Map<String, dynamic> json, {
    int? esperada,
  }) {
    final plazas = (json['plazas'] as List<dynamic>)
        .map((value) => _plaza(value as Map<String, dynamic>))
        .toList();
    final tamano = _int(json, 'tamano', minimum: 1);
    final actual = _int(json, 'pagina', minimum: 1);
    if (tamano != 20 ||
        (esperada != null && actual != esperada) ||
        plazas.length > tamano) {
      throw const FormatException();
    }
    return PaginaPlazas(
      total: _int(json, 'total'),
      pagina: actual,
      tamano: tamano,
      plazas: plazas,
    );
  }

  static String _errorAsistente(http.Response response) {
    switch (response.statusCode) {
      case 404:
        try {
          final error = jsonDecode(utf8.decode(response.bodyBytes));
          if (error is Map<String, dynamic> &&
              error['codigo'] == 'NO_ENCONTRADO') {
            return 'La plaza no está disponible.';
          }
        } on FormatException {
          // Una ruta ausente o una respuesta de un proxy no identifica una plaza.
        }
        return 'El asistente de plazas no está disponible.';
      case 422:
        return 'Revisa la consulta e inténtalo nuevamente.';
      case 503:
        return 'El asistente de plazas no está disponible. Puedes reintentar.';
      case 504:
        return 'La consulta de plazas tardó demasiado. Puedes reintentar.';
      default:
        return 'No se pudo completar la consulta de plazas. Puedes reintentar.';
    }
  }

  @override
  Future<RespuestaAsistentePlazas> consultarPlazas(String consulta) async {
    final texto = consulta.trim();
    if (texto.isEmpty || texto.runes.length > 500) {
      throw const ConsultaFailure('Escribe una consulta de 1 a 500 caracteres.');
    }
    final uri = _baseUrl.replace(
      pathSegments: ['api', 'v1', 'asistente', 'plazas'],
    );
    final json = await _solicitar(
      () => _client.post(
        uri,
        headers: {
          'Accept': 'application/json',
          'Content-Type': 'application/json; charset=utf-8',
        },
        body: jsonEncode({'consulta': texto}),
      ),
      _errorAsistente,
    );
    return _decode(() {
      if (_string(json, 'consulta') != texto) throw const FormatException();
      switch (_string(json, 'estado')) {
        case 'no_soportada':
          if (json.containsKey('datos') ||
              json.containsKey('origen') ||
              json.containsKey('operacion')) {
            throw const FormatException();
          }
          return const AsistenteNoSoportada();
        case 'resultado':
          if (_string(json, 'origen') != 'SQL') throw const FormatException();
          final datos = json['datos'] as Map<String, dynamic>;
          return switch (_string(json, 'operacion')) {
            'catalogos' => AsistenteCatalogos(_catalogos(datos)),
            'listar' => AsistenteListado(_paginaPlazas(datos)),
            'detalle' => AsistenteDetalle(_plaza(datos)),
            _ => throw const FormatException(),
          };
        default:
          throw const FormatException();
      }
    });
  }

  @override
  Future<List<String>> catalogos() async {
    final json = await _get(['catalogos']);
    return _decode(() => _catalogos(json));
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
    return _decode(() => _paginaPlazas(json, esperada: pagina));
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

  @override
  Future<RespuestaDocumental> responder(String consulta) async {
    final q = normalizarConsultaRespuesta(consulta);
    if (q.isEmpty || q.runes.length > 500) {
      throw const ConsultaFailure(
        'Escribe una consulta de 1 a 500 caracteres.',
      );
    }
    final uri = _baseUrl.replace(
      pathSegments: ['api', 'v1', 'documentos', 'responder'],
    );
    final http.Response response;
    try {
      response = await _client
          .post(
            uri,
            headers: {
              'Accept': 'application/json',
              'Content-Type': 'application/json; charset=utf-8',
            },
            body: jsonEncode({'consulta': q}),
          )
          .timeout(const Duration(seconds: 30));
    } on TimeoutException {
      throw const ConsultaFailure(
        'La solicitud tardó demasiado. Puedes reintentar.',
      );
    } on http.ClientException {
      throw const ConsultaFailure(
        'No se pudo conectar con el servicio. Puedes reintentar.',
      );
    }
    return _decode(() {
      final status = response.statusCode;
      if (!{200, 422, 429, 503, 504}.contains(status)) {
        throw const ConsultaFailure(
          'No se pudo generar la respuesta. Puedes buscar evidencia o reintentar.',
        );
      }
      final json =
          jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
      if (status != 200) throw _falloRespuesta(json, status);
      return _respuesta(json, q);
    });
  }

  static Map<String, dynamic> _objeto(Object? value, Set<String> campos) {
    if (value is! Map<String, dynamic> ||
        value.length != campos.length ||
        !campos.every(value.containsKey)) {
      throw const FormatException();
    }
    return value;
  }

  static String _texto(Map<String, dynamic> json, String key) {
    final value = _string(json, key);
    if (normalizarConsultaRespuesta(value).isEmpty) {
      throw const FormatException();
    }
    return value;
  }

  static final _idCita = RegExp(r'^F[1-5]$');
  static final _version = RegExp(r'^[a-f0-9]{64}$');
  static final _urlFuente = RegExp(r'^https?://[^/?#@]+(?:[/?#].*)?$');
  static final _espacioOBarra = RegExp(
    r'[\u0000-\u0020\u007f-\u009f\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\\]',
  );

  static Map<String, FuenteRespuesta> _fuentes(Object? value) {
    if (value is! List || value.length > 5) throw const FormatException();
    final fuentes = <String, FuenteRespuesta>{};
    for (final item in value) {
      final json = _objeto(item, {
        'cita_id',
        'documento_id',
        'titulo',
        'version',
        'pagina',
        'texto',
        'fuente_url',
      });
      final id = _string(json, 'cita_id');
      final version = _string(json, 'version');
      final url = _string(json, 'fuente_url');
      if (!_idCita.hasMatch(id) ||
          fuentes.containsKey(id) ||
          !_version.hasMatch(version) ||
          !_urlFuente.hasMatch(url) ||
          _espacioOBarra.hasMatch(url)) {
        throw const FormatException();
      }
      fuentes[id] = FuenteRespuesta(
        citaId: id,
        documentoId: _texto(json, 'documento_id'),
        titulo: _texto(json, 'titulo'),
        version: version,
        pagina: _int(json, 'pagina', minimum: 1),
        texto: _texto(json, 'texto'),
        fuente: _source(json),
      );
    }
    return Map.unmodifiable(fuentes);
  }

  static RespuestaDocumental _respuesta(
    Map<String, dynamic> json,
    String consulta,
  ) {
    _objeto(json, {'consulta', 'estado', 'afirmaciones', 'fuentes'});
    if (_string(json, 'consulta') != consulta) throw const FormatException();
    final estado = switch (json['estado']) {
      'respondida' => EstadoRespuestaDocumental.respondida,
      'sin_evidencia' => EstadoRespuestaDocumental.sinEvidencia,
      _ => throw const FormatException(),
    };
    final fuentes = _fuentes(json['fuentes']);
    final items = json['afirmaciones'] as List<dynamic>;
    if (estado == EstadoRespuestaDocumental.sinEvidencia) {
      if (items.isNotEmpty || fuentes.isNotEmpty) throw const FormatException();
    } else if (items.isEmpty || items.length > 3 || fuentes.isEmpty) {
      throw const FormatException();
    }
    final usadas = <String>{};
    final afirmaciones = items.map((item) {
      final json = _objeto(item, {'texto', 'citas'});
      final texto = _texto(json, 'texto');
      final citas = (json['citas'] as List<dynamic>).cast<String>();
      if (texto.runes.length > 400 ||
          citas.isEmpty ||
          citas.length > 5 ||
          citas.toSet().length != citas.length ||
          !citas.every(fuentes.containsKey)) {
        throw const FormatException();
      }
      usadas.addAll(citas);
      return AfirmacionDocumental(
        texto: texto,
        citas: List.unmodifiable(citas),
      );
    }).toList();
    if (usadas.length != fuentes.length) throw const FormatException();
    return RespuestaDocumental(
      consulta: consulta,
      estado: estado,
      afirmaciones: List.unmodifiable(afirmaciones),
      fuentes: fuentes,
    );
  }

  static RespuestaFailure _falloRespuesta(
    Map<String, dynamic> json,
    int status,
  ) {
    final (codigo, esperado, mensaje) = switch (status) {
      422 => (
        CodigoFalloRespuesta.entradaInvalida,
        'ENTRADA_INVALIDA',
        'Revisa la consulta e inténtalo nuevamente.',
      ),
      429 => (
        CodigoFalloRespuesta.generacionOcupada,
        'GENERACION_OCUPADA',
        'Ya hay una generación en curso. Puedes reintentar.',
      ),
      503 => (
        CodigoFalloRespuesta.generacionNoDisponible,
        'GENERACION_NO_DISPONIBLE',
        'No se pudo generar la respuesta. Puedes reintentar.',
      ),
      _ => (
        CodigoFalloRespuesta.generacionAgotada,
        'GENERACION_AGOTADA',
        'La generación tardó demasiado. Puedes reintentar.',
      ),
    };
    _objeto(json, {
      'codigo',
      'mensaje',
      'id_solicitud',
      if (status != 422) 'fuentes',
    });
    _texto(json, 'mensaje');
    if (_string(json, 'codigo') != esperado) throw const FormatException();
    final fuentes = status == 422
        ? const <String, FuenteRespuesta>{}
        : _fuentes(json['fuentes']);
    if (status == 429 && fuentes.isNotEmpty) throw const FormatException();
    return RespuestaFailure(
      mensaje,
      codigo: codigo,
      idSolicitud: _texto(json, 'id_solicitud'),
      fuentes: fuentes,
    );
  }
}

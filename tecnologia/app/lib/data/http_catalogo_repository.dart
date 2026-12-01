import 'dart:async';
import 'dart:convert';
import 'package:http/http.dart' as http;
import '../core/app_config.dart';
import '../domain/catalogo_repository.dart';
import '../domain/consulta_repository.dart';

class CatalogoFailure extends ConsultaFailure {
  const CatalogoFailure(
    super.mensaje, {
    required this.codigo,
    required this.idSolicitud,
  });
  final String codigo, idSolicitud;
}

class HttpCatalogoRepository implements CatalogoRepository {
  HttpCatalogoRepository({
    required AppConfig config,
    required http.Client client,
    this.timeout = const Duration(seconds: 15),
  }) : _base = config.apiBaseUrl,
       _client = client;
  final Uri _base;
  final http.Client _client;
  final Duration timeout;
  static final _hash = RegExp(r'^[a-f0-9]{64}$');
  static bool _idValido(String id) =>
      RegExp(r'^[a-zA-Z0-9_-]{1,80}$').hasMatch(id) &&
      !{'opciones', 'desde-documento'}.contains(id);
  static bool _etiqueta(String v, [int max = 100]) =>
      v.trim().isNotEmpty && v.runes.length <= max;
  static Never _invalido() => throw const ConsultaFailure(
    'Revisa los filtros o la publicación e inténtalo nuevamente.',
  );
  static Never _formato() => throw const FormatException();
  static Map<String, dynamic> _objeto(Object? value, Set<String> keys) {
    if (value is! Map<String, dynamic> ||
        value.length != keys.length ||
        !keys.every(value.containsKey)) {
      _formato();
    }
    return value;
  }

  static String _texto(Map<String, dynamic> m, String k) {
    final v = m[k];
    if (v is! String || v.trim().isEmpty) _formato();
    return v;
  }

  static int _numero(Object? v, {int min = 0, int max = 2147483647}) {
    if (v is! int || v < min || v > max) _formato();
    return v;
  }

  static T _decode<T>(T Function() f) {
    try {
      return f();
    } on FormatException {
      throw const ConsultaFailure(
        'El catálogo devolvió una respuesta no válida.',
      );
    } on TypeError {
      throw const ConsultaFailure(
        'El catálogo devolvió una respuesta no válida.',
      );
    }
  }

  Future<Map<String, dynamic>> _get(
    List<String> tail, [
    Map<String, String>? query,
  ]) async {
    final uri = _base.replace(
      pathSegments: ['api', 'v1', 'publicaciones', ...tail],
      queryParameters: query,
    );
    final http.Response response;
    try {
      response = await _client
          .get(uri, headers: {'Accept': 'application/json'})
          .timeout(timeout);
    } on TimeoutException {
      throw const ConsultaFailure(
        'El catálogo tardó demasiado. Puedes reintentar.',
      );
    } on http.ClientException {
      throw const ConsultaFailure(
        'No se pudo conectar con el catálogo. Puedes reintentar.',
      );
    }
    return _decode(() {
      if (response.statusCode != 200) {
        final status = response.statusCode;
        if (!{404, 422, 503}.contains(status)) {
          throw const ConsultaFailure(
            'No se pudo cargar el catálogo. Puedes reintentar.',
          );
        }
        final error = _objeto(jsonDecode(utf8.decode(response.bodyBytes)), {
          'codigo',
          'mensaje',
          'id_solicitud',
        });
        final codigo = _texto(error, 'codigo'),
            id = _texto(error, 'id_solicitud');
        _texto(error, 'mensaje');
        final esperado = {
          404: 'NO_ENCONTRADO',
          422: 'ENTRADA_INVALIDA',
          503: 'SERVICIO_NO_DISPONIBLE',
        }[status];
        if (codigo != esperado ||
            (response.headers['x-request-id'] != null &&
                response.headers['x-request-id'] != id)) {
          _formato();
        }
        throw CatalogoFailure(
          switch (status) {
            404 => 'La publicación no está disponible.',
            422 =>
              'Revisa los filtros o la publicación e inténtalo nuevamente.',
            _ => 'El catálogo no está disponible. Puedes reintentar.',
          },
          codigo: codigo,
          idSolicitud: id,
        );
      }
      final value = jsonDecode(utf8.decode(response.bodyBytes));
      if (value is! Map<String, dynamic>) _formato();
      return value;
    });
  }

  static Publicacion decodificarResumen(Object? value) => _publicacion(value);

  static Publicacion _publicacion(Object? value, {bool ficha = false}) {
    final m = _objeto(value, {
      'id',
      'titulo',
      'tipo',
      'fecha_publicacion',
      'ugel',
      'fuente_url',
      'version',
      if (ficha) 'relacionadas',
    });
    final id = _texto(m, 'id'),
        titulo = _texto(m, 'titulo'),
        tipo = _texto(m, 'tipo'),
        fecha = _texto(m, 'fecha_publicacion'),
        url = _texto(m, 'fuente_url'),
        version = _texto(m, 'version');
    final date = DateTime.tryParse(fecha);
    final ugel = m['ugel'];
    final fuente = Uri.tryParse(url);
    if (!_idValido(id) ||
        !_etiqueta(tipo) ||
        !_hash.hasMatch(version) ||
        !RegExp(r'^\d{4}-\d{2}-\d{2}$').hasMatch(fecha) ||
        date == null ||
        date.year < 1900 ||
        date.year > 9999 ||
        '${date.year.toString().padLeft(4, '0')}-${date.month.toString().padLeft(2, '0')}-${date.day.toString().padLeft(2, '0')}' !=
            fecha ||
        (ugel != null && (ugel is! String || !_etiqueta(ugel))) ||
        fuente == null ||
        !{'https', 'http'}.contains(fuente.scheme) ||
        fuente.host.isEmpty ||
        fuente.userInfo.isNotEmpty ||
        RegExp(r'\s').hasMatch(url) ||
        url.contains('\\')) {
      _formato();
    }
    final relacionadas = <Publicacion>[];
    if (ficha) {
      if (m['relacionadas'] is! List) _formato();
      final ids = {id};
      for (final item in m['relacionadas'] as List) {
        final r = _publicacion(item);
        if (!ids.add(r.id)) _formato();
        relacionadas.add(r);
      }
    }
    return Publicacion(
      id: id,
      titulo: titulo,
      tipo: tipo,
      fecha: fecha,
      fuente: fuente,
      version: version,
      ugel: ugel as String?,
      relacionadas: List.unmodifiable(relacionadas),
    );
  }

  @override
  Future<PaginaPublicaciones> listar(FiltroCatalogo filtro) async {
    final q = filtro.texto.trim();
    if (q.runes.length > 200 ||
        filtro.pagina < 1 ||
        filtro.pagina > 2147483647 ||
        (filtro.anio != null && (filtro.anio! < 1900 || filtro.anio! > 9999)) ||
        (filtro.tipo != null && !_etiqueta(filtro.tipo!)) ||
        (filtro.ugel != null && !_etiqueta(filtro.ugel!))) {
      _invalido();
    }
    final data = await _get([], {
      'pagina': '${filtro.pagina}',
      if (q.isNotEmpty) 'q': q,
      if (filtro.tipo != null) 'tipo': filtro.tipo!,
      if (filtro.anio != null) 'anio': '${filtro.anio}',
      if (filtro.ugel != null) 'ugel': filtro.ugel!,
    });
    return _decode(() {
      final m = _objeto(data, {'items', 'pagina', 'tamano', 'total'});
      final pagina = _numero(m['pagina'], min: 1),
          tamano = _numero(m['tamano'], min: 1),
          total = _numero(m['total']);
      if (pagina != filtro.pagina || tamano != 20 || m['items'] is! List) {
        _formato();
      }
      final items = (m['items'] as List).map((p) => _publicacion(p)).toList();
      if (items.length > 20 ||
          items.map((p) => p.id).toSet().length != items.length ||
          items.length > total ||
          (items.isNotEmpty && (pagina - 1) * 20 + items.length > total)) {
        _formato();
      }
      return PaginaPublicaciones(
        items: List.unmodifiable(items),
        pagina: pagina,
        total: total,
        tamano: tamano,
      );
    });
  }

  @override
  Future<OpcionesCatalogo> opciones() async {
    final m = await _get(['opciones']);
    return _decode(() {
      _objeto(m, {'tipos', 'anios', 'ugels'});
      List<String> etiquetas(String key) {
        final v = m[key];
        if (v is! List || !v.every((x) => x is String && _etiqueta(x))) {
          _formato();
        }
        final list = v.cast<String>();
        if (list.toSet().length != list.length) _formato();
        return List.unmodifiable(list);
      }

      final years = m['anios'];
      if (years is! List) _formato();
      final anios = years.map((a) => _numero(a, min: 1900, max: 9999)).toList();
      if (anios.toSet().length != anios.length) _formato();
      return OpcionesCatalogo(
        tipos: etiquetas('tipos'),
        anios: List.unmodifiable(anios),
        ugels: etiquetas('ugels'),
      );
    });
  }

  @override
  Future<Publicacion> detalle(String publicacionId) async {
    if (!_idValido(publicacionId)) _invalido();
    final m = await _get([publicacionId]);
    return _decode(() {
      final p = _publicacion(m, ficha: true);
      if (p.id != publicacionId) _formato();
      return p;
    });
  }

  @override
  Future<Publicacion> desdeDocumento(String documentoId, String version) async {
    if (!_etiqueta(documentoId, 200) || !_hash.hasMatch(version)) _invalido();
    final m = await _get(
      ['desde-documento'],
      {'documento_id': documentoId, 'version': version},
    );
    return _decode(() => _publicacion(m, ficha: true));
  }
}

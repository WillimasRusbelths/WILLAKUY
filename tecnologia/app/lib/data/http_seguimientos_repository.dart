import 'dart:async';
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:flutter/foundation.dart';
import '../core/app_config.dart';
import '../domain/catalogo_repository.dart';
import '../domain/consulta_repository.dart';
import '../domain/seguimientos_repository.dart';
import 'credencial_store.dart';
import 'http_catalogo_repository.dart';

class HttpSeguimientosRepository implements SeguimientosRepository {
  HttpSeguimientosRepository({
    required AppConfig config,
    required http.Client client,
    required this.cookie,
    this.store,
    this.timeout = const Duration(seconds: 15),
  }) : _base = config.apiBaseUrl,
       _client = client {
    if (!cookie && store == null) {
      throw ArgumentError('Android requiere almacenamiento seguro.');
    }
  }
  final Uri _base;
  final http.Client _client;
  final bool cookie;
  final CredencialStore? store;
  final Duration timeout;
  String? _credencial;
  Future<void>? _preparacion;
  int _generacion = 0;
  Future<void>? _registro;
  static final _token = RegExp(r'^[A-Za-z0-9_-]{43}$');
  static final _id = RegExp(r'^[A-Za-z0-9_-]{1,80}$');
  static final _hash = RegExp(r'^[a-f0-9]{64}$');

  Future<T> _seguro<T>(Future<T> Function() f) async {
    try {
      return await f();
    } on ConsultaFailure {
      rethrow;
    } on TimeoutException {
      throw const ConsultaFailure(
        'El servicio tardó demasiado. Puedes reintentar.',
      );
    } on http.ClientException {
      throw const ConsultaFailure(
        'No se pudo conectar. Revisa tu conexión y reintenta.',
      );
    } on FormatException {
      throw const ConsultaFailure(
        'El servicio devolvió una respuesta no válida.',
      );
    } on TypeError {
      throw const ConsultaFailure(
        'El servicio devolvió una respuesta no válida.',
      );
    } on Exception {
      throw const ConsultaFailure(
        'No se pudo acceder a la instalación segura. Puedes reintentar.',
      );
    }
  }

  Future<http.Response> _enviar(
    String method,
    List<String> ruta, {
    Object? body,
    int? pagina,
  }) async {
    final uri = _base.replace(
      pathSegments: ['api', 'v1', ...ruta],
      queryParameters: pagina == null ? null : {'pagina': '$pagina'},
    );
    final request = http.Request(method, uri)..followRedirects = false;
    request.headers['Accept'] = 'application/json';
    if (!cookie && _credencial != null) {
      request.headers['Authorization'] = 'Bearer $_credencial';
    }
    if (body != null) {
      request.headers['Content-Type'] = 'application/json';
      request.body = jsonEncode(body);
    }
    return await (() async => http.Response.fromStream(
      await _client.send(request),
    ))().timeout(timeout);
  }

  Future<void> _registrar(int generacion) async {
    if (generacion != _generacion) return;
    final pendiente = _registro;
    if (pendiente != null) return pendiente;
    final f = _crear();
    _registro = f;
    try {
      await f;
    } finally {
      _registro = null;
    }
  }

  Future<void> _crear() async {
    final response = await _enviar(
      'POST',
      ['instalaciones'],
      body: {'transporte': cookie ? 'cookie' : 'cabecera'},
    );
    _estado(response, {201});
    final m = _map(response);
    if (m['transporte'] != (cookie ? 'cookie' : 'cabecera')) {
      throw const FormatException();
    }
    if (!cookie) {
      final token = m['credencial'];
      if (token is! String || !_token.hasMatch(token)) {
        throw const FormatException();
      }
      await store!.guardar(token);
      _credencial = token;
    }
    _generacion++;
  }

  Future<void> _cargarCredencial() async {
    _credencial = await store!.leer();
    if (_credencial != null && !_token.hasMatch(_credencial!)) {
      await store!.borrar();
      _credencial = null;
    }
  }

  Future<http.Response> _autorizada(
    String method,
    List<String> ruta,
    Set<int> estados, {
    int? pagina,
  }) async {
    if (!cookie) {
      try {
        await (_preparacion ??= _cargarCredencial());
      } on Exception {
        _preparacion = null;
        rethrow;
      }
      if (_credencial == null) await _registrar(_generacion);
    }
    final generacion = _generacion;
    var response = await _enviar(method, ruta, pagina: pagina);
    if (response.statusCode == 401) {
      await _registrar(generacion);
      response = await _enviar(method, ruta, pagina: pagina);
    }
    _estado(response, estados);
    return response;
  }

  static void _estado(http.Response r, Set<int> aceptados) {
    if (aceptados.contains(r.statusCode)) return;
    throw ConsultaFailure(switch (r.statusCode) {
      401 =>
        'No se pudo conservar la instalación. En web, abre el servicio desde el mismo sitio y reintenta.',
      404 => 'La publicación o el aviso ya no está disponible.',
      422 =>
        'No se pudo completar la operación. Actualiza la vista y reintenta.',
      _ => 'Seguimientos y avisos no están disponibles. Puedes reintentar.',
    });
  }

  static Map<String, dynamic> _map(http.Response r) =>
      _obj(jsonDecode(utf8.decode(r.bodyBytes)));
  static Map<String, dynamic> _obj(Object? v) {
    if (v is! Map<String, dynamic>) throw const FormatException();
    return v;
  }

  static List<dynamic> _items(Map<String, dynamic> m) {
    if (m['items'] is! List) throw const FormatException();
    return m['items'] as List;
  }

  static DateTime _fecha(Object? v) {
    if (v is! String || !RegExp(r'^\d{4}-\d{2}-\d{2}T').hasMatch(v)) {
      throw const FormatException();
    }
    final fecha = DateTime.tryParse(v);
    if (fecha == null) throw const FormatException();
    return fecha;
  }

  static int _numero(Object? v, {int min = 0}) {
    if (v is! int || v < min || v > 2147483647) throw const FormatException();
    return v;
  }

  static Publicacion _publicacion(Object? v) =>
      HttpCatalogoRepository.decodificarResumen(v);
  static Seguimiento _seguimiento(Object? v) {
    final m = _obj(v);
    final alcance = AlcanceSeguimiento.values
        .where((a) => a.name == m['alcance'])
        .firstOrNull;
    if (alcance == null) throw const FormatException();
    return Seguimiento(
      alcance: alcance,
      publicacion: _publicacion(m['publicacion']),
      creadoEn: _fecha(m['creado_en']),
    );
  }

  static int _avisoId(Object? value) {
    // La API usa bigint. En web se rechaza cualquier ID que JSON no puede
    // representar exactamente, evitando marcar otro aviso por redondeo.
    if (value is! int || value < 1 || (kIsWeb && value > 9007199254740991)) {
      throw const FormatException();
    }
    return value;
  }

  static Aviso _aviso(Object? v) {
    final m = _obj(v);
    if (!{'nueva_version', 'publicacion_relacionada'}.contains(m['motivo']) ||
        m['version'] is! String ||
        !_hash.hasMatch(m['version']) ||
        (m['relacionada_con'] != null &&
            (m['relacionada_con'] is! String ||
                !_id.hasMatch(m['relacionada_con'])))) {
      throw const FormatException();
    }
    return Aviso(
      id: _avisoId(m['id']),
      motivo: m['motivo'],
      version: m['version'],
      publicacion: _publicacion(m['publicacion']),
      creadoEn: _fecha(m['creado_en']),
      leidoEn: m['leido_en'] == null ? null : _fecha(m['leido_en']),
      relacionadaCon: m['relacionada_con'] as String?,
    );
  }

  @override
  Future<List<Seguimiento>> listar() => _seguro(() async {
    final items = _items(
      _map(await _autorizada('GET', ['seguimientos'], {200})),
    ).map(_seguimiento).toList();
    if (items.map((s) => (s.publicacion.id, s.alcance)).toSet().length !=
        items.length) {
      throw const FormatException();
    }
    return List.unmodifiable(items);
  });
  @override
  Future<Seguimiento> seguir(String id, AlcanceSeguimiento alcance) =>
      _seguro(() async {
        _validarId(id);
        final s = _seguimiento(
          _map(
            await _autorizada(
              'PUT',
              ['seguimientos', alcance.name, id],
              {200, 201},
            ),
          ),
        );
        if (s.publicacion.id != id || s.alcance != alcance) {
          throw const FormatException();
        }
        return s;
      });
  @override
  Future<void> dejarDeSeguir(String id, AlcanceSeguimiento alcance) =>
      _seguro(() async {
        _validarId(id);
        await _autorizada('DELETE', ['seguimientos', alcance.name, id], {204});
      });
  @override
  Future<PaginaAvisos> avisos(int pagina) => _seguro(() async {
    _numero(pagina, min: 1);
    final m = _map(await _autorizada('GET', ['avisos'], {200}, pagina: pagina));
    final items = _items(m).map(_aviso).toList();
    final total = _numero(m['total']), pendientes = _numero(m['pendientes']);
    if (_numero(m['pagina'], min: 1) != pagina ||
        m['tamano'] != 20 ||
        pendientes > total ||
        items.length > 20 ||
        items.length > total ||
        items.map((a) => a.id).toSet().length != items.length ||
        (items.isNotEmpty && (pagina - 1) * 20 + items.length > total)) {
      throw const FormatException();
    }
    return PaginaAvisos(
      items: List.unmodifiable(items),
      pagina: pagina,
      total: total,
      pendientes: pendientes,
    );
  });
  @override
  Future<Aviso> leer(int id) => _seguro(() async {
    _avisoId(id);
    final a = _aviso(
      _map(await _autorizada('PUT', ['avisos', '$id', 'lectura'], {200})),
    );
    if (a.id != id || a.leidoEn == null) throw const FormatException();
    return a;
  });
  static void _validarId(String id) {
    if (!_id.hasMatch(id)) {
      throw const ConsultaFailure('La publicación no es válida.');
    }
  }
}

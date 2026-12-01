import 'dart:async';
import 'dart:convert';
import 'package:http/http.dart' as http;
import '../domain/admin_repository.dart';

/// Solo recibe un cliente del mismo origen en web. Nunca lee cookies HttpOnly.
class HttpAdminRepository implements AdminRepository {
  HttpAdminRepository({required Uri origin, required this.client})
    : origin = _origin(origin);
  final Uri origin;
  final http.Client client;
  static final _uuid = RegExp(
    r'^[a-fA-F0-9]{8}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{4}-[a-fA-F0-9]{12}$',
  );
  static final _hex = RegExp(r'^[a-f0-9]{64}$');

  static Uri _origin(Uri u) {
    if (!{'http', 'https'}.contains(u.scheme) ||
        u.host.isEmpty ||
        u.userInfo.isNotEmpty ||
        u.hasQuery ||
        u.hasFragment ||
        !{'', '/'}.contains(u.path)) {
      throw ArgumentError('Se requiere el origen del portal.');
    }
    return u;
  }

  Future<Map<String, dynamic>> _request(
    String method,
    String path, {
    Map<String, Object>? body,
    String? csrf,
    bool empty = false,
  }) async {
    try {
      final req = http.Request(method, origin.resolve('/api/v1/admin/$path'))
        ..followRedirects = false
        ..headers['Accept'] = 'application/json';
      if (csrf != null) req.headers['X-CSRF-Token'] = csrf;
      if (body != null) {
        req.headers['Content-Type'] = 'application/json';
        req.body = jsonEncode(body);
      }
      final response = await (() async {
        final stream = await client.send(req);
        // Acotar lectura de respuestas de identidad, incluidos los errores.
        final bytes = <int>[];
        await for (final chunk in stream.stream) {
          if (bytes.length + chunk.length > 65536) {
            throw const AdminFailure('respuesta_invalida');
          }
          bytes.addAll(chunk);
        }
        return http.Response.bytes(
          bytes,
          stream.statusCode,
          headers: stream.headers,
        );
      })().timeout(const Duration(seconds: 15));
      if (empty && (response.statusCode == 204 || response.statusCode == 401)) {
        return {};
      }
      if (response.statusCode != 200) {
        var codigo = 'servicio_no_disponible';
        String? solicitud;
        try {
          final error = jsonDecode(response.body);
          if (error is Map<String, dynamic>) {
            if (error['codigo'] is String &&
                RegExp(r'^[a-z_]{1,80}$').hasMatch(error['codigo'])) {
              codigo = error['codigo'];
            }
            if (error['id_solicitud'] is String &&
                RegExp(
                  r'^[a-zA-Z0-9_-]{1,100}$',
                ).hasMatch(error['id_solicitud'])) {
              solicitud = error['id_solicitud'];
            }
          }
        } on FormatException {
          /* Error seguro, sin reflejar el cuerpo. */
        }
        throw AdminFailure(
          codigo,
          status: response.statusCode,
          solicitud: solicitud,
        );
      }
      if (!(response.headers['content-type'] ?? '').toLowerCase().startsWith(
        'application/json',
      )) {
        throw const AdminFailure('respuesta_invalida');
      }
      final data = jsonDecode(response.body);
      if (data is! Map<String, dynamic>) {
        throw const AdminFailure('respuesta_invalida');
      }
      return data;
    } on AdminFailure {
      rethrow;
    } on TimeoutException {
      throw const AdminFailure('conexion_agotada');
    } on http.ClientException {
      throw const AdminFailure('conexion_no_disponible');
    } on FormatException {
      throw const AdminFailure('respuesta_invalida');
    }
  }

  String _string(Map<String, dynamic> d, String key, RegExp pattern) {
    final v = d[key];
    if (v is! String || !pattern.hasMatch(v)) {
      throw const AdminFailure('respuesta_invalida');
    }
    return v;
  }

  DateTime _date(Map<String, dynamic> d) {
    final value = d['vence_en'];
    final date = value is String && value.endsWith('Z')
        ? DateTime.tryParse(value)
        : null;
    if (date == null) throw const AdminFailure('respuesta_invalida');
    return date.toUtc();
  }

  AdminSession _session(Map<String, dynamic> d) {
    if (d['requiere_reautenticacion'] is! bool) {
      throw const AdminFailure('respuesta_invalida');
    }
    final correo = _string(d, 'correo', RegExp(r'^[^\s@]+@[^\s@]+$'));
    if (correo.length > 254) throw const AdminFailure('respuesta_invalida');
    return AdminSession(
      id: _string(d, 'administrador_id', _uuid),
      correo: correo,
      csrf: _string(d, 'csrf_token', _hex),
      vence: _date(d),
      reautenticar: d['requiere_reautenticacion'],
    );
  }

  @override
  Future<AdminSession> consultarSesion() async =>
      _session(await _request('GET', 'sesion'));
  @override
  Future<AdminChallenge> emitirDesafio() async {
    final d = await _request('GET', 'sesion/desafio');
    return AdminChallenge(
      id: _string(d, 'desafio_id', _uuid),
      nonce: _string(d, 'nonce', _hex),
      csrf: _string(d, 'csrf_token', _hex),
      vence: _date(d),
    );
  }

  @override
  Future<AdminSession> ingresar(
    String credential,
    AdminChallenge desafio,
  ) async {
    if (credential.isEmpty || credential.length > 8192) {
      throw const AdminFailure('credencial_invalida');
    }
    return _session(
      await _request(
        'POST',
        'sesion/google',
        csrf: desafio.csrf,
        body: {'credential': credential, 'desafio_id': desafio.id},
      ),
    );
  }

  @override
  Future<void> cerrarSesion(String csrf) async {
    await _request('POST', 'sesion/cerrar', csrf: csrf, empty: true);
  }
}

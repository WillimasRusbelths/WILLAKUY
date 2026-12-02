import 'dart:async';
import 'dart:convert';
import 'package:http/http.dart' as http;
import '../domain/admin_repository.dart';
import '../domain/admin_documents_repository.dart';
import 'package:http_parser/http_parser.dart';

/// Solo recibe un cliente del mismo origen en web. Nunca lee cookies HttpOnly.
class HttpAdminRepository implements AdminRepository, AdminDocumentsRepository {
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

  static final _documentId = RegExp(r'^[a-zA-Z0-9_-]{1,80}$');
  static Never _invalidDocument() =>
      throw const AdminFailure('respuesta_invalida');

  String _docString(Map<String, dynamic> d, String key) {
    final value = d[key];
    if (value is! String || value.trim().isEmpty) _invalidDocument();
    return value;
  }

  String? _nullableString(Map<String, dynamic> d, String key) {
    if (!d.containsKey(key)) _invalidDocument();
    return d[key] == null ? null : _docString(d, key);
  }

  DateTime _docTime(Object? value) {
    final date = value is String && value.endsWith('Z')
        ? DateTime.tryParse(value)
        : null;
    if (date == null) _invalidDocument();
    return date.toUtc();
  }

  AdminDocument _document(Object? value) {
    if (value is! Map<String, dynamic>) _invalidDocument();
    final d = value;
    final id = _docString(d, 'id');
    final pub = _nullableString(d, 'publicacion_id');
    final state = _docString(d, 'estado_documento');
    final ocr = _nullableString(d, 'estado_ocr');
    final date = _nullableString(d, 'fecha_documento');
    final url = _nullableString(d, 'fuente_oficial_url');
    if (!_documentId.hasMatch(id) ||
        (pub != null && !_documentId.hasMatch(pub)) ||
        !adminDocumentStates.containsKey(state) ||
        (ocr != null && !adminOcrStates.containsKey(ocr)) ||
        (date != null && !validAdminDate(date)) ||
        (url != null && !validOfficialUrl(url)) ||
        d['revision'] is! int ||
        (d['revision'] as int) < 1 ||
        !d.containsKey('publicado_en')) {
      _invalidDocument();
    }
    return AdminDocument(
      id: id,
      publicationId: pub,
      title: _docString(d, 'titulo'),
      type: _docString(d, 'tipo'),
      ugel: _nullableString(d, 'ugel'),
      documentDate: date,
      officialUrl: url,
      state: state,
      ocrState: ocr,
      revision: d['revision'],
      loadedAt: _docTime(d['cargado_en']),
      publishedAt: d['publicado_en'] == null
          ? null
          : _docTime(d['publicado_en']),
    );
  }

  /// Un solo envío. Nunca reintenta una mutación ni sigue redirecciones.
  Future<http.Response> _documentRequest(http.BaseRequest request) async {
    request.followRedirects = false;
    request.headers['Accept'] = 'application/json';
    try {
      return await (() async {
        final response = await client.send(request);
        final bytes = <int>[];
        await for (final chunk in response.stream) {
          if (bytes.length + chunk.length > 2 * 1024 * 1024) _invalidDocument();
          bytes.addAll(chunk);
        }
        return http.Response.bytes(
          bytes,
          response.statusCode,
          headers: response.headers,
        );
      })().timeout(const Duration(seconds: 30));
    } on TimeoutException {
      throw const AdminFailure('conexion_agotada');
    } on http.ClientException {
      throw const AdminFailure('conexion_no_disponible');
    }
  }

  Map<String, dynamic> _documentJson(http.Response r) {
    if (!{200, 201}.contains(r.statusCode)) {
      String code = 'servicio_no_disponible';
      String? request;
      try {
        final data = jsonDecode(r.body);
        if (data is Map<String, dynamic>) {
          final c = data['codigo'], id = data['id_solicitud'];
          if (c is String && RegExp(r'^[a-z_]{1,80}$').hasMatch(c)) code = c;
          if (id is String && _documentId.hasMatch(id)) request = id;
        }
      } on FormatException {
        /* No reflejar HTML ni contenido privado. */
      }
      throw AdminFailure(code, status: r.statusCode, solicitud: request);
    }
    if (!(r.headers['content-type'] ?? '').toLowerCase().startsWith(
      'application/json',
    )) {
      _invalidDocument();
    }
    try {
      final data = jsonDecode(r.body);
      if (data is! Map<String, dynamic>) _invalidDocument();
      return data;
    } on FormatException {
      _invalidDocument();
    }
  }

  @override
  Future<AdminDocumentList> listarDocumentos({
    int pagina = 1,
    String q = '',
    String? estado,
  }) async {
    if (pagina < 1 ||
        (estado != null && !adminDocumentStates.containsKey(estado))) {
      throw const AdminFailure('entrada_invalida', status: 422);
    }
    final uri = origin
        .resolve('/api/v1/admin/documentos')
        .replace(
          queryParameters: {
            'pagina': '$pagina',
            if (q.trim().isNotEmpty) 'q': q.trim(),
            'estado': ?estado,
          },
        );
    final response = await _documentRequest(http.Request('GET', uri));
    final data = _documentJson(response);
    if (response.statusCode != 200 ||
        data['pagina'] != pagina ||
        data['tamano'] != 20 ||
        data['total'] is! int ||
        data['total'] < 0 ||
        data['items'] is! List ||
        (data['items'] as List).length > 20) {
      _invalidDocument();
    }
    final items = (data['items'] as List).map(_document).toList();
    final total = data['total'] as int;
    final expected = (total - (pagina - 1) * 20).clamp(0, 20);
    if (items.length != expected ||
        items.map((e) => e.id).toSet().length != items.length) {
      _invalidDocument();
    }
    return AdminDocumentList(
      page: pagina,
      total: total,
      items: List.unmodifiable(items),
    );
  }

  @override
  Future<AdminDocumentUpload> cargarDocumento({
    required AdminDocumentDraft draft,
    required AdminPdf pdf,
    required String csrf,
  }) async {
    draft.validate();
    pdf.validate();
    if (!_hex.hasMatch(csrf)) {
      throw const AdminFailure('csrf_invalido', status: 403);
    }
    final request =
        http.MultipartRequest(
            'POST',
            origin.resolve('/api/v1/admin/documentos'),
          )
          ..headers['X-CSRF-Token'] = csrf
          ..fields.addAll(draft.fields)
          ..files.add(
            http.MultipartFile.fromBytes(
              'archivo',
              pdf.bytes,
              filename: pdf.name.replaceAll(RegExp(r'[^a-zA-Z0-9_.-]'), '_'),
              contentType: MediaType('application', 'pdf'),
            ),
          );
    final response = await _documentRequest(request);
    final document = _document(_documentJson(response));
    return AdminDocumentUpload(document, reused: response.statusCode == 200);
  }
}

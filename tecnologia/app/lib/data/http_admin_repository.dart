import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';
import 'package:http/http.dart' as http;
import '../domain/admin_repository.dart';
import '../domain/admin_team_repository.dart';
import '../domain/admin_review_repository.dart';
import '../domain/admin_documents_repository.dart';
import 'package:http_parser/http_parser.dart';

/// Solo recibe un cliente del mismo origen en web. Nunca lee cookies HttpOnly.
class HttpAdminRepository implements AdminRepository, AdminDocumentsRepository, AdminReviewRepository,
        AdminTeamRepository {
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
    int expectedStatus = 200,
    Map<String, String>? query,
    bool confirm = false,
  }) async {
    try {
      final uri = origin.resolve('/api/v1/admin/$path').replace(queryParameters: query);
      final req = http.Request(method, uri)
        ..followRedirects = false
        ..headers['Accept'] = 'application/json';
      if (csrf != null) req.headers['X-CSRF-Token'] = csrf;
      if (confirm) req.headers['X-Confirmar'] = 'true';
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
      if (response.statusCode != expectedStatus) {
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
      if (expectedStatus == 204) return {};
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

  @override
  Future<AdminSession> reauthenticate(
    String credential,
    AdminChallenge challenge,
  ) async {
    if (credential.isEmpty || credential.length > 8192) {
      throw const AdminFailure('credencial_invalida');
    }
    return _session(await _request(
      'POST', 'sesion/reauth',
      csrf: challenge.csrf,
      body: {'credential': credential, 'desafio_id': challenge.id},
    ));
  }

  AdminTeamPage<T> _teamPage<T>(
    Map<String, dynamic> data,
    int page,
    T Function(Map<String, dynamic>) read,
  ) {
    final size = data['tamano'], total = data['total'], items = data['items'];
    if (data['pagina'] != page || size != 20 || total is! int ||
        total < 0 || items is! List || items.length > 20 || items.length > total) {
      _invalidDocument();
    }
    return AdminTeamPage(page, 20, total, List.unmodifiable(items.map((item) {
      if (item is! Map<String, dynamic>) _invalidDocument();
      return read(item);
    })));
  }

  AdminAccount _adminAccount(Map<String, dynamic> row) {
    final state = row['estado'];
    if (state != 'activo' && state != 'pendiente') _invalidDocument();
    final active = state == 'activo';
    final data = row[active ? 'administrador' : 'autorizacion'];
    if (data is! Map<String, dynamic>) _invalidDocument();
    final email = _string(data, 'correo', RegExp(r'^[^\s@]+@[^\s@]+$'));
    if (email.length > 254) _invalidDocument();
    return AdminAccount(
      id: _string(data, 'id', _uuid),
      email: email,
      active: active,
      since: _docTime(data[active ? 'vinculado_en' : 'autorizado_en']),
    );
  }

  AdminAuditEvent _adminAudit(Map<String, dynamic> row) {
    final reason = row['motivo'];
    if (!row.containsKey('motivo') || (reason != null && reason is! String)) {
      _invalidDocument();
    }
    return AdminAuditEvent(
      id: _string(row, 'id', _documentId),
      actor: _string(row, 'actor_id', _uuid),
      action: _docString(row, 'accion'),
      resource: _string(row, 'recurso_id', _documentId),
      at: _docTime(row['ocurrido_en']),
      result: _docString(row, 'resultado'),
      reason: reason as String?,
    );
  }

  @override
  Future<AdminTeamPage<AdminAccount>> listAdminAccounts(int page) async =>
      _teamPage(await _request('GET', 'administradores',
        query: {'pagina': '$page'}), page, _adminAccount);

  @override
  Future<AdminTeamPage<AdminAuditEvent>> listAdminAudit(
    int page, AdminAuditFilter filter,
  ) async => _teamPage(await _request('GET', 'historial',
    query: {'pagina': '$page', ...filter.query}), page, _adminAudit);

  @override
  Future<void> authorizeAdmin(String email, String csrf) async {
    await _request('POST', 'administradores/autorizaciones',
      csrf: csrf, expectedStatus: 201,
      body: {'correo': email, 'confirmar': true});
  }

  @override
  Future<void> cancelAdminAuthorization(String id, String csrf) async {
    if (!_uuid.hasMatch(id)) throw const AdminFailure('entrada_invalida');
    await _request('DELETE', 'administradores/autorizaciones/$id',
      csrf: csrf, expectedStatus: 204, confirm: true);
  }

  @override
  Future<void> revokeAdmin(String id, String reason, String csrf) async {
    if (!_uuid.hasMatch(id)) throw const AdminFailure('entrada_invalida');
    await _request('POST', 'administradores/$id/revocacion',
      csrf: csrf, expectedStatus: 204,
      body: {'motivo': reason, 'confirmar': true});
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
  Future<http.Response> _documentRequest(http.BaseRequest request, {
    String accept = 'application/json', int maximum = 2 * 1024 * 1024,
  }) async {
    request.followRedirects = false;
    request.headers['Accept'] = accept;
    try {
      return await (() async {
        final response = await client.send(request);
        final bytes = <int>[];
        await for (final chunk in response.stream) {
          if (bytes.length + chunk.length > maximum) _invalidDocument();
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

  Map<String, dynamic> _documentJson(http.Response r, {
    Set<int> success = const {200, 201},
  }) {
    if (!success.contains(r.statusCode)) {
      String code = 'servicio_no_disponible';
      String? request, attempt;
      try {
        final data = jsonDecode(r.body);
        if (data is Map<String, dynamic>) {
          final c = data['codigo'], id = data['id_solicitud'];
          if (c is String && RegExp(r'^[a-z_]{1,80}$').hasMatch(c)) code = c;
          if (id is String && _documentId.hasMatch(id)) request = id;
          final attemptId = data['intento_id'];
          if (attemptId is String && validReviewId(attemptId)) {
            attempt = attemptId;
          }
        }
      } on FormatException {
        /* No reflejar HTML ni contenido privado. */
      }
      throw AdminFailure(code, status: r.statusCode, solicitud: request, intentoId: attempt);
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

  String _reviewId(String id) {
    if (!validReviewId(id)) {
      throw const AdminFailure('entrada_invalida', status: 422);
    }
    return id;
  }

  String _versionPath(String id, String hash) {
    if (!validReviewHash(hash)) {
      throw const AdminFailure('entrada_invalida', status: 422);
    }
    return 'documentos/${_reviewId(id)}/versiones/$hash';
  }

  Future<Map<String, dynamic>> _reviewJson(String method, String path, {
    Map<String, Object>? body,
    String? csrf,
    int? revision,
    Set<int> success = const {200},
  }) async {
    final req = http.Request(method, origin.resolve('/api/v1/admin/$path'));
    if (method != 'GET') {
      if (csrf == null || !_hex.hasMatch(csrf)) {
        throw const AdminFailure('csrf_invalido', status: 403);
      }
      req.headers['X-CSRF-Token'] = csrf;
      req.headers['Content-Type'] = 'application/json';
      req.bodyBytes = utf8.encode(jsonEncode(body));
      if (revision != null) {
        if (revision < 1) {
          throw const AdminFailure('entrada_invalida', status: 422);
        }
        req.headers['If-Match'] = '"$revision"';
      }
    }
    return _documentJson(await _documentRequest(req), success: success);
  }

  AdminOcrAttempt _attempt(Object? value, String id, String hash) {
    if (value is! Map<String, dynamic>) _invalidDocument();
    final attemptId = _docString(value, 'id');
    final state = _docString(value, 'estado');
    final failure = _nullableString(value, 'codigo_fallo');
    if (!validReviewId(attemptId) || value['documento_id'] != id ||
        value['version'] != hash || !adminOcrStates.containsKey(state) ||
        value['reintento_permitido'] is! bool) {
      _invalidDocument();
    }
    return AdminOcrAttempt(attemptId, state, failure, value['reintento_permitido']);
  }

  @override
  Future<AdminReviewDocument> reviewDocument(String id) async {
    final data = await _reviewJson('GET', 'documentos/${_reviewId(id)}');
    final document = _document(data);
    final entries = data['versiones'];
    if (document.id != id || entries is! List) _invalidDocument();
    final versions = <AdminReviewVersion>[];
    final hashes = <String>{};
    for (final item in entries) {
      if (item is! Map<String, dynamic> || item['documento_id'] != id) {
        _invalidDocument();
      }
      final hash = _docString(item, 'version');
      final count = item['paginas'];
      if (!validReviewHash(hash) || !hashes.add(hash) ||
          count is! int || count < 1 || count > 20 ||
          !item.containsKey('ultimo_intento')) {
        _invalidDocument();
      }
      final attempt = item['ultimo_intento'];
      versions.add(AdminReviewVersion(hash, count,
          attempt == null ? null : _attempt(attempt, id, hash)));
    }
    return AdminReviewDocument(document, List.unmodifiable(versions));
  }

  @override
  Future<Uint8List> reviewPdf(String id, String hash) async {
    final path = _versionPath(id, hash);
    final request = http.Request('GET', origin.resolve('/api/v1/admin/$path/pdf'));
    final response = await _documentRequest(request,
        accept: 'application/pdf', maximum: maxAdminPdfBytes);
    if (response.statusCode != 200) _documentJson(response, success: const {});
    final type = response.headers['content-type']?.split(';').first.trim().toLowerCase();
    final bytes = response.bodyBytes;
    if (type != 'application/pdf' || bytes.length < 5 ||
        String.fromCharCodes(bytes.take(5)) != '%PDF-') {
      _invalidDocument();
    }
    return bytes;
  }

  AdminReviewPage _reviewPage(Object? item) {
    if (item is! Map<String, dynamic>) _invalidDocument();
    final page = item['pagina'], revision = item['revision'];
    final original = item['texto_ocr'], correction = item['texto_revision'];
    final published = item['incluida_en_publicacion'];
    if (page is! int || page < 1 || page > 20 || revision is! int || revision < 1 ||
        original is! String || !item.containsKey('texto_revision') ||
        (correction != null && correction is! String) || published is! bool) {
      _invalidDocument();
    }
    return AdminReviewPage(page, original, correction as String?, revision, published);
  }

  @override
  Future<List<AdminReviewPage>> reviewPages(String id, String hash) async {
    final data = await _reviewJson('GET', '${_versionPath(id, hash)}/paginas');
    final items = data['items'];
    if (items is! List || items.length > 20) _invalidDocument();
    final pages = items.map(_reviewPage).toList()..sort((a, b) => a.number.compareTo(b.number));
    if (pages.map((p) => p.number).toSet().length != pages.length) {
      _invalidDocument();
    }
    return List.unmodifiable(pages);
  }

  @override
  Future<AdminOcrAttempt> reviewAttempt(String id, String hash, String attemptId) async {
    final data = await _reviewJson('GET', 'intentos/${_reviewId(attemptId)}');
    final attempt = _attempt(data, id, hash);
    if (attempt.id != attemptId) _invalidDocument();
    return attempt;
  }

  @override
  Future<AdminOcrAttempt> startReviewOcr(String id, String hash, String csrf,
      {required bool confirmUncertain}) async {
    final data = await _reviewJson('POST', '${_versionPath(id, hash)}/intentos',
      csrf: csrf, success: const {200, 202},
      body: {'confirmar_reenvio_incierto': confirmUncertain});
    return _attempt(data, id, hash);
  }

  @override
  Future<AdminReviewPage> saveReviewPage(String id, String hash,
      AdminReviewPage page, String text, String csrf) async {
    if (page.number < 1 || page.number > 20) {
      throw const AdminFailure('entrada_invalida', status: 422);
    }
    final data = await _reviewJson(
      'PATCH', '${_versionPath(id, hash)}/paginas/${page.number}',
      csrf: csrf, revision: page.revision, body: {'texto': text});
    final saved = _reviewPage(data);
    if (saved.number != page.number) _invalidDocument();
    return saved;
  }

  void _checkPublication(Map<String, dynamic> data, String id, String state, {String? hash}) {
    final version = _docString(data, 'version');
    if (data['documento_id'] != id || data['estado_documento'] != state ||
        !validReviewId(_docString(data, 'publicacion_id')) ||
        !validReviewHash(version) || (hash != null && hash != version) ||
        data['revision'] is! int || (data['revision'] as int) < 1) {
      _invalidDocument();
    }
    _docTime(data['publicado_en']);
  }

  @override
  Future<void> publishReview(AdminDocument document, AdminReviewVersion version, {
    required Set<int> approved, required List<String> related, required String csrf,
  }) async {
    if (approved.isEmpty || approved.any((n) => n < 1 || n > version.pageCount) ||
        related.toSet().length != related.length ||
        related.any((id) => !validReviewId(id)) || document.documentDate == null) {
      throw const AdminFailure('entrada_invalida', status: 422);
    }
    final data = await _reviewJson(
      'POST', '${_versionPath(document.id, version.hash)}/publicacion',
      csrf: csrf, revision: document.revision, body: {
        'confirmar': true,
        'paginas_aprobadas': approved.toList()..sort(),
        'paginas_excluidas': [
          for (var i = 1; i <= version.pageCount; i++)
            if (!approved.contains(i)) i,
        ],
        'relaciones': related,
      });
    _checkPublication(data, document.id, 'publicado', hash: version.hash);
  }

  @override
  Future<void> withdrawReview(AdminDocument document, String reason, String csrf) async {
    final motive = reason.trim();
    if (motive.isEmpty || motive.length > 500) {
      throw const AdminFailure('entrada_invalida', status: 422);
    }
    final data = await _reviewJson(
      'POST', 'documentos/${_reviewId(document.id)}/retiro', csrf: csrf,
      revision: document.revision, body: {'motivo': motive, 'confirmar': true});
    _checkPublication(data, document.id, 'retirado');
  }
}

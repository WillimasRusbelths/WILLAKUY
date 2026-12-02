import 'dart:typed_data';
import 'admin_repository.dart';

const maxAdminPdfBytes = 10 * 1024 * 1024;
const adminDocumentStates = <String, String>{
  'borrador': 'Borrador',
  'pendiente': 'Pendiente',
  'procesando': 'Procesando',
  'por_revisar': 'Por revisar',
  'publicado': 'Publicado',
  'retirado': 'Retirado',
  'error': 'Error',
};
const adminOcrStates = <String, String>{
  'registrado': 'Registrado',
  'procesando': 'Procesando',
  'completado': 'Completado',
  'fallido': 'Fallido',
  'interrumpido': 'Interrumpido',
  'resultado_incierto': 'Resultado incierto',
};

bool validAdminDate(String value) {
  if (!RegExp(r'^\d{4}-\d{2}-\d{2}$').hasMatch(value)) return false;
  final d = DateTime.tryParse(value);
  return d != null &&
      d.year > 0 &&
      d.toIso8601String().substring(0, 10) == value;
}

bool validOfficialUrl(String value) {
  final u = Uri.tryParse(value);
  return u != null &&
      {'http', 'https'}.contains(u.scheme) &&
      u.host.isNotEmpty &&
      u.userInfo.isEmpty &&
      !RegExp(r'\s').hasMatch(value);
}

class AdminPdf {
  AdminPdf({required this.name, required Uint8List bytes})
    : bytes = Uint8List.fromList(bytes).asUnmodifiableView();
  final String name;
  final Uint8List bytes;
  void validate() {
    if (bytes.length > maxAdminPdfBytes) {
      throw const AdminFailure('pdf_demasiado_grande', status: 413);
    }
    // Prevalidación de firma. La estructura, páginas y cifrado los valida ADM-06.
    if (!name.toLowerCase().endsWith('.pdf') ||
        bytes.length < 5 ||
        String.fromCharCodes(bytes.take(5)) != '%PDF-') {
      throw const AdminFailure('pdf_invalido', status: 422);
    }
  }
}

typedef AdminPdfPicker = Future<AdminPdf?> Function();

class AdminDocumentDraft {
  const AdminDocumentDraft({
    required this.title,
    required this.type,
    this.ugel,
    this.documentDate,
    this.officialUrl,
  });
  final String title, type;
  final String? ugel, documentDate, officialUrl;
  Map<String, String> get fields => {
    'titulo': title.trim(),
    'tipo': type.trim(),
    if (ugel != null && ugel!.trim().isNotEmpty) 'ugel': ugel!.trim(),
    if (documentDate != null && documentDate!.trim().isNotEmpty)
      'fecha_documento': documentDate!.trim(),
    if (officialUrl != null && officialUrl!.trim().isNotEmpty)
      'fuente_oficial_url': officialUrl!.trim(),
  };
  void validate() {
    final f = fields;
    if (f['titulo']!.isEmpty ||
        f['tipo']!.isEmpty ||
        (f['fecha_documento'] != null &&
            !validAdminDate(f['fecha_documento']!)) ||
        (f['fuente_oficial_url'] != null &&
            !validOfficialUrl(f['fuente_oficial_url']!))) {
      throw const AdminFailure('entrada_invalida', status: 422);
    }
  }
}

class AdminDocument {
  const AdminDocument({
    required this.id,
    required this.publicationId,
    required this.title,
    required this.type,
    required this.ugel,
    required this.documentDate,
    required this.officialUrl,
    required this.state,
    required this.ocrState,
    required this.revision,
    required this.loadedAt,
    required this.publishedAt,
  });
  final String id, title, type, state;
  final String? publicationId, ugel, documentDate, officialUrl, ocrState;
  final int revision;
  final DateTime loadedAt;
  final DateTime? publishedAt;
}

class AdminDocumentList {
  const AdminDocumentList({
    required this.page,
    required this.total,
    required this.items,
  });
  final int page, total;
  final List<AdminDocument> items;
  bool get hasNext => page * 20 < total;
}

class AdminDocumentUpload {
  const AdminDocumentUpload(this.document, {required this.reused});
  final AdminDocument document;
  final bool reused;
}

abstract interface class AdminDocumentsRepository {
  Future<AdminDocumentList> listarDocumentos({
    int pagina = 1,
    String q = '',
    String? estado,
  });
  Future<AdminDocumentUpload> cargarDocumento({
    required AdminDocumentDraft draft,
    required AdminPdf pdf,
    required String csrf,
  });
}

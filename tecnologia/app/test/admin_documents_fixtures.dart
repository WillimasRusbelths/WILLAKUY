// Datos sintéticos, exclusivamente para pruebas de ADM-12.
import 'dart:typed_data';
import 'package:willakuy_app/domain/admin_documents_repository.dart';
import 'package:willakuy_app/domain/admin_repository.dart';

const adminTestGoogleId = '123-test.apps.googleusercontent.com';
const adminTestCsrf =
    'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa';
AdminPdf testPdf() => AdminPdf(
  name: 'sintetico.pdf',
  bytes: Uint8List.fromList('%PDF-1.4\n%%EOF'.codeUnits),
);
const testDraft = AdminDocumentDraft(
  title: 'Resolución sintética',
  type: 'Resolución',
);
Map<String, Object?> documentJson({
  String id = 'doc-1',
  String state = 'borrador',
}) => {
  'id': id,
  'publicacion_id': null,
  'titulo': 'Resolución sintética',
  'tipo': 'Resolución',
  'ugel': null,
  'fecha_documento': null,
  'fuente_oficial_url': null,
  'estado_documento': state,
  'estado_ocr': null,
  'revision': 1,
  'cargado_en': '2026-12-02T02:30:00Z',
  'publicado_en': null,
};
AdminDocument testDocument({String id = 'doc-1'}) => AdminDocument(
  id: id,
  publicationId: null,
  title: 'Resolución sintética',
  type: 'Resolución',
  ugel: null,
  documentDate: null,
  officialUrl: null,
  state: 'borrador',
  ocrState: null,
  revision: 1,
  loadedAt: DateTime.utc(2026, 12, 2, 2, 30),
  publishedAt: null,
);

class AdminTestAccess implements AdminRepository {
  @override
  Future<AdminSession> consultarSesion() async => AdminSession(
    id: 'admin-sintetico',
    correo: 'admin@example.com',
    csrf: adminTestCsrf,
    vence: DateTime.utc(2030),
    reautenticar: false,
  );
  @override
  Future<void> cerrarSesion(String csrf) async {}
  @override
  Future<AdminChallenge> emitirDesafio() async => throw UnimplementedError();
  @override
  Future<AdminSession> ingresar(String credential, AdminChallenge desafio) =>
      consultarSesion();
}

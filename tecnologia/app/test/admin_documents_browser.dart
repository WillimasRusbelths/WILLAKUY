// Harness exclusivo de pruebas: sesión sintética y HTTP documental controlado.
import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:http/browser_client.dart';
import 'package:willakuy_app/data/http_admin_repository.dart';
import 'package:willakuy_app/domain/admin_documents_repository.dart';
import 'package:willakuy_app/domain/admin_repository.dart';
import 'package:willakuy_app/presentation/admin/admin_access_controller.dart';
import 'package:willakuy_app/presentation/admin/admin_access_view.dart';
import 'package:willakuy_app/presentation/theme.dart';
import 'admin_documents_fixtures.dart';

class BrowserDocuments extends AdminTestAccess
    implements AdminDocumentsRepository {
  final http = HttpAdminRepository(
    origin: Uri.parse(Uri.base.origin),
    client: BrowserClient()..withCredentials = true,
  );
  // Los temporizadores del navegador solo admiten demoras de unos 24 días.
  @override
  Future<AdminSession> consultarSesion() async {
    final session = await super.consultarSesion();
    return AdminSession(
      id: session.id,
      correo: session.correo,
      csrf: session.csrf,
      vence: DateTime.now().toUtc().add(const Duration(minutes: 15)),
      reautenticar: session.reautenticar,
    );
  }

  @override
  Future<AdminDocumentList> listarDocumentos({
    int pagina = 1,
    String q = '',
    String? estado,
  }) => http.listarDocumentos(pagina: pagina, q: q, estado: estado);
  @override
  Future<AdminDocumentUpload> cargarDocumento({
    required AdminDocumentDraft draft,
    required AdminPdf pdf,
    required String csrf,
  }) => http.cargarDocumento(draft: draft, pdf: pdf, csrf: csrf);
}

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  SemanticsBinding.instance.ensureSemantics();
  final access = AdminAccessController(
    BrowserDocuments(),
    clientId: adminTestGoogleId,
  );
  await access.prepare();
  runApp(
    MaterialApp(
      theme: willakuyTheme(),
      locale: const Locale('es'),
      supportedLocales: const [Locale('es')],
      localizationsDelegates: GlobalMaterialLocalizations.delegates,
      home: AdminEntryPage(controller: access),
    ),
  );
}

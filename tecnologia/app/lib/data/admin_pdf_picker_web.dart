import 'dart:async';
import 'dart:js_interop';
import 'package:web/web.dart' as web;
import '../domain/admin_documents_repository.dart';
import '../domain/admin_repository.dart';

Future<AdminPdf?> seleccionarPdfAdministrativo() async {
  final input = web.HTMLInputElement()
    ..type = 'file'
    ..accept = '.pdf,application/pdf'
    ..multiple = false;
  final selected = Completer<web.File?>();
  input.addEventListener(
    'change',
    ((web.Event _) {
      if (!selected.isCompleted) selected.complete(input.files?.item(0));
    }).toJS,
  );
  input.addEventListener(
    'cancel',
    ((web.Event _) {
      if (!selected.isCompleted) selected.complete(null);
    }).toJS,
  );
  input.click();
  try {
    final file = await selected.future;
    if (file == null) return null;
    if (file.size > maxAdminPdfBytes) {
      throw const AdminFailure('pdf_demasiado_grande', status: 413);
    }
    final buffer = await file.arrayBuffer().toDart;
    final pdf = AdminPdf(name: file.name, bytes: buffer.toDart.asUint8List());
    pdf.validate();
    return pdf;
  } on AdminFailure {
    rethrow;
  } catch (_) {
    throw const AdminFailure('lectura_pdf_fallida');
  } finally {
    input.remove();
  }
}

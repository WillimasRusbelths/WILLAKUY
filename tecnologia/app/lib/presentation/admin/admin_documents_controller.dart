import 'package:flutter/foundation.dart';
import '../../domain/admin_documents_repository.dart';
import '../../domain/admin_repository.dart';

String adminDocumentsError(AdminFailure e) {
  if (e.status == 401) return 'Tu sesión ha vencido. Vuelve a iniciar sesión.';
  if (e.status == 403) {
    return e.codigo == 'acceso_denegado'
        ? 'Tu cuenta ya no tiene permiso para administrar documentos.'
        : 'No se pudo autorizar la operación. Vuelve a iniciar sesión.';
  }
  if (e.status == 409) {
    return 'El archivo o sus datos entran en conflicto con un documento existente. Revisa el listado antes de volver a enviarlo.';
  }
  if (e.status == 413) return 'El PDF supera el límite de 10 MiB.';
  if (e.codigo == 'pdf_invalido') {
    return 'Selecciona un PDF válido, sin contraseña y de 1 a 20 páginas.';
  }
  if (e.status == 422) {
    return 'Revisa los datos, la fecha y el PDF: debe tener de 1 a 20 páginas y no tener contraseña.';
  }
  if (e.status == 429) {
    return 'Hay varias solicitudes en curso. Espera y vuelve a intentarlo.';
  }
  if (e.status == 404 || e.status == 405) {
    return 'La gestión de documentos todavía no está habilitada en este servidor.';
  }
  return 'No pudimos confirmar la operación. Comprueba tu conexión y vuelve a intentarlo.';
}

class AdminDocumentsController extends ChangeNotifier {
  AdminDocumentsController(this.repository);
  final AdminDocumentsRepository repository;
  AdminDocumentList? list;
  AdminFailure? listError, uploadError;
  AdminDocumentUpload? saved;
  bool loading = false, uploading = false, uncertain = false;
  int page = 1;
  String query = '';
  String? state;
  int _generation = 0;
  bool _disposed = false;
  void _emit() {
    if (!_disposed) notifyListeners();
  }

  Future<void> load({
    int? pagina,
    String? q,
    String? estado,
    bool filters = false,
  }) async {
    if (_disposed) return;
    final generation = ++_generation;
    if (filters) {
      query = q?.trim() ?? '';
      state = estado;
    }
    page = pagina ?? page;
    list = null;
    loading = true;
    listError = null;
    _emit();
    try {
      final result = await repository.listarDocumentos(
        pagina: page,
        q: query,
        estado: state,
      );
      if (!_disposed && generation == _generation) list = result;
    } catch (e) {
      if (!_disposed && generation == _generation) {
        listError = e is AdminFailure
            ? e
            : const AdminFailure('servicio_no_disponible');
      }
    } finally {
      if (!_disposed && generation == _generation) {
        loading = false;
        _emit();
      }
    }
  }

  Future<void> upload(
    AdminDocumentDraft draft,
    AdminPdf pdf,
    String csrf,
  ) async {
    if (_disposed || uploading || saved != null || uncertain) return;
    uploading = true;
    uploadError = null;
    _emit();
    try {
      final result = await repository.cargarDocumento(
        draft: draft,
        pdf: pdf,
        csrf: csrf,
      );
      if (!_disposed) saved = result;
    } catch (e) {
      if (!_disposed) {
        uploadError = e is AdminFailure
            ? e
            : const AdminFailure('servicio_no_disponible');
        uncertain =
            uploadError!.status == null ||
            uploadError!.status! >= 500 ||
            (uploadError!.status! >= 300 && uploadError!.status! < 400);
      }
    } finally {
      if (!_disposed) {
        uploading = false;
        _emit();
      }
    }
  }

  void confirmRetry() {
    if (!uploading) {
      uncertain = false;
      _emit();
    }
  }

  void newDraft() {
    if (uploading || uncertain) return;
    saved = null;
    uploadError = null;
    _emit();
  }

  @override
  void dispose() {
    _disposed = true;
    _generation++;
    super.dispose();
  }
}

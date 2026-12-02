import 'dart:typed_data';

import 'admin_documents_repository.dart';

bool validReviewId(String value) =>
    RegExp(r'^[a-zA-Z0-9_-]{1,80}$').hasMatch(value);
bool validReviewHash(String value) =>
    RegExp(r'^[a-f0-9]{64}$').hasMatch(value);

class AdminOcrAttempt {
  const AdminOcrAttempt(this.id, this.state, this.failure, this.canRetry);
  final String id, state;
  final String? failure;
  final bool canRetry;
  bool get running => state == 'registrado' || state == 'procesando';
  bool get uncertain =>
      state == 'resultado_incierto' || state == 'interrumpido';
}

class AdminReviewVersion {
  const AdminReviewVersion(this.hash, this.pageCount, this.attempt);
  final String hash;
  final int pageCount;
  final AdminOcrAttempt? attempt;
}

class AdminReviewDocument {
  const AdminReviewDocument(this.document, this.versions);
  final AdminDocument document;
  final List<AdminReviewVersion> versions;
}

class AdminReviewPage {
  const AdminReviewPage(this.number, this.original, this.correction,
      this.revision, this.published);
  final int number, revision;
  final String original;
  final String? correction;
  final bool published;
  String get text => correction ?? original;
}

abstract interface class AdminReviewRepository {
  Future<AdminReviewDocument> reviewDocument(String id);
  Future<Uint8List> reviewPdf(String id, String hash);
  Future<List<AdminReviewPage>> reviewPages(String id, String hash);
  Future<AdminOcrAttempt> reviewAttempt(String id, String hash, String attemptId);
  Future<AdminOcrAttempt> startReviewOcr(String id, String hash, String csrf,
      {required bool confirmUncertain});
  Future<AdminReviewPage> saveReviewPage(String id, String hash,
      AdminReviewPage page, String text, String csrf);
  Future<void> publishReview(AdminDocument document, AdminReviewVersion version,
      {required Set<int> approved, required List<String> related,
      required String csrf});
  Future<void> withdrawReview(AdminDocument document, String reason, String csrf);
}

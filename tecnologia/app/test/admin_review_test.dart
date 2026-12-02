import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:willakuy_app/app.dart';
import 'package:willakuy_app/data/http_admin_repository.dart';
import 'package:willakuy_app/domain/admin_documents_repository.dart';
import 'package:willakuy_app/domain/admin_repository.dart';
import 'package:willakuy_app/domain/admin_review_repository.dart';

import 'admin_documents_fixtures.dart';
import 'admin_documents_test.dart' show FakeDocuments;
import 'fixtures.dart';

final hash = 'b' * 64;
const id = 'doc-1';
const done = AdminOcrAttempt('int-1', 'completado', null, false);
const uncertain = AdminOcrAttempt('int-1', 'resultado_incierto', 'resultado_incierto', true);
const pageOne = AdminReviewPage(1, 'Texto original', null, 2, false);
const pageTwo = AdminReviewPage(2, '', null, 1, false);

AdminDocument sample({String state = 'borrador', int revision = 8}) =>
    AdminDocument(
      id: id, publicationId: state == 'borrador' ? null : 'pub-1',
      title: 'Documento sintético', type: 'resolución', ugel: null,
      documentDate: '2026-12-01', officialUrl: null, state: state,
      ocrState: 'completado', revision: revision,
      loadedAt: DateTime.utc(2026, 12, 1), publishedAt: null,
    );

class FakeReview extends FakeDocuments implements AdminReviewRepository {
  AdminDocument document = sample();
  AdminOcrAttempt? attempt = done;
  AdminReviewPage page = pageOne;
  bool timeout = false, denied = false;
  final ocrCalls = <bool>[];
  final checks = <String>[];
  Completer<void>? publishing;
  int posts = 0;
  String? reason;

  @override
  Future<AdminReviewDocument> reviewDocument(String id) async =>
      AdminReviewDocument(document, [AdminReviewVersion(hash, 2, attempt)]);

  @override
  Future<Uint8List> reviewPdf(String id, String hash) async {
    if (denied) throw const AdminFailure('acceso_denegado', status: 403);
    return testPdf().bytes;
  }

  @override
  Future<List<AdminReviewPage>> reviewPages(String id, String hash) async =>
      [page, pageTwo];

  @override
  Future<AdminOcrAttempt> reviewAttempt(String id, String hash, String attemptId) async {
    checks.add(attemptId);
    return attempt!;
  }

  @override
  Future<AdminOcrAttempt> startReviewOcr(String id, String hash, String csrf,
      {required bool confirmUncertain}) async {
    ocrCalls.add(confirmUncertain);
    if (timeout) {
      attempt = uncertain;
      throw const AdminFailure('resultado_incierto', status: 504, intentoId: 'int-1');
    }
    return attempt = done;
  }

  @override
  Future<AdminReviewPage> saveReviewPage(String id, String hash, AdminReviewPage original,
      String text, String csrf) async {
    expect(original.revision, 2);
    document = sample(revision: 9);
    return page = AdminReviewPage(1, original.original, text, 3, false);
  }

  @override
  Future<void> publishReview(AdminDocument document, AdminReviewVersion version,
      {required Set<int> approved, required List<String> related, required String csrf}) async {
    posts++;
    expect(document.revision, 9);
    expect(approved, {1});
    await publishing?.future;
    this.document = sample(state: 'publicado', revision: 10);
  }

  @override
  Future<void> withdrawReview(AdminDocument document, String value, String csrf) async {
    expect(document.revision, 10);
    reason = value;
    this.document = sample(state: 'retirado', revision: 11);
  }
}

Future<void> tap(WidgetTester t, String label) async {
  final target = find.text(label).first;
  await t.ensureVisible(target);
  await t.tap(target);
  await t.pumpAndSettle();
}

Future<void> openReview(WidgetTester t, FakeReview review, {double width = 1400}) async {
  t.view.physicalSize = Size(width, 1000);
  t.view.devicePixelRatio = 1;
  addTearDown(t.view.resetPhysicalSize);
  addTearDown(t.view.resetDevicePixelRatio);
  await t.pumpWidget(WillakuyApp(
    repository: FakeRepository(), administracion: review,
    googleClientId: adminTestGoogleId, initialRoute: '/admin',
  ));
  await t.pumpAndSettle();
  await tap(t, 'Revisar documento');
}

void main() {
  testWidgets('corrige sin alterar el OCR, publica una vez y retira con motivo', (t) async {
    final review = FakeReview();
    await openReview(t, review);
    await tap(t, 'Corregir texto');
    await t.enterText(find.byType(TextField).first, 'Corrección sintética');
    await tap(t, 'Guardar corrección');
    expect(find.text('Texto original'), findsOneWidget);
    expect(find.text('Corrección sintética'), findsOneWidget);
    await tap(t, 'Incluir esta página al publicar');
    await tap(t, 'Revisar publicación');
    expect(find.text('Publicación parcial. Páginas excluidas: 2.'), findsOneWidget);
    review.publishing = Completer<void>();
    final button = find.widgetWithText(FilledButton, 'Publicar ahora');
    final submit = t.widget<FilledButton>(button).onPressed!;
    submit();
    submit();
    await t.pump();
    expect(review.posts, 1);
    review.publishing!.complete();
    await t.pumpAndSettle();
    await tap(t, 'Retirar publicación');
    await tap(t, 'Retirar ahora');
    expect(review.reason, isNull);
    await t.enterText(find.byType(TextField).first, 'Documento reemplazado');
    await tap(t, 'Retirar ahora');
    expect(review.reason, 'Documento reemplazado');
    expect(find.text('Retiro confirmado.'), findsOneWidget);
  });

  testWidgets('OCR 504 exige consultar el intento y confirmar reenvío', (t) async {
    final review = FakeReview()..attempt = null..timeout = true;
    await openReview(t, review, width: 390);
    await tap(t, 'Iniciar OCR');
    await tap(t, 'Confirmar OCR');
    expect(review.ocrCalls, [false]);
    expect(review.checks, isEmpty);
    final retry = find.widgetWithText(OutlinedButton, 'Reenviar OCR');
    expect(t.widget<OutlinedButton>(retry).onPressed, isNull);
    await tap(t, 'Actualizar estado');
    expect(review.checks, ['int-1']);
    expect(review.ocrCalls, [false]);
    review.timeout = false;
    await tap(t, 'Reenviar OCR');
    await tap(t, 'Confirmar OCR');
    expect(review.ocrCalls, [false, true]);
    await tap(t, 'Texto OCR');
    expect(find.text('Texto de la página 1'), findsOneWidget);
    expect(t.takeException(), isNull);
  });

  testWidgets('403 del PDF desmonta la revisión', (t) async {
    final review = FakeReview()..denied = true;
    await openReview(t, review);
    expect(find.text('Revisión documental'), findsNothing);
    expect(find.text('Acceso administrativo'), findsOneWidget);
  });

  test('publicación manda la versión, revisión, CSRF y páginas excluidas', () async {
    final repository = HttpAdminRepository(origin: Uri.parse('https://portal.example'),
      client: MockClient((request) async {
        expect(request.method, 'POST');
        expect(request.headers['If-Match'], '"8"');
        expect(request.headers['X-CSRF-Token'], adminTestCsrf);
        expect(request.followRedirects, false);
        expect(request.url.path, '/api/v1/admin/documentos/$id/versiones/$hash/publicacion');
        expect(jsonDecode(utf8.decode(request.bodyBytes)), {
          'confirmar': true, 'paginas_aprobadas': [2], 'paginas_excluidas': [1, 3],
          'relaciones': ['pub-2'],
        });
        return http.Response(jsonEncode({
          'publicacion_id': 'pub-1', 'documento_id': id, 'version': hash,
          'estado_documento': 'publicado', 'revision': 9,
          'publicado_en': '2026-12-01T12:00:00Z',
        }), 200, headers: {'content-type': 'application/json'});
      }));
    await repository.publishReview(sample(), AdminReviewVersion(hash, 3, done),
      approved: {2}, related: ['pub-2'], csrf: adminTestCsrf);
  });

  test('HTTP 504 conserva el intento sin volver a enviar el POST', () async {
    var posts = 0;
    final repository = HttpAdminRepository(origin: Uri.parse('https://portal.example'),
      client: MockClient((request) async {
        posts++;
        expect(request.method, 'POST');
        expect(jsonDecode(request.body), {'confirmar_reenvio_incierto': false});
        return http.Response('{"codigo":"resultado_incierto","intento_id":"int-1"}',
          504, headers: {'content-type': 'application/json'});
      }));
    await expectLater(repository.startReviewOcr(id, hash, adminTestCsrf, confirmUncertain: false),
      throwsA(isA<AdminFailure>().having((e) => e.intentoId, 'intento', 'int-1')));
    expect(posts, 1);
  });
}

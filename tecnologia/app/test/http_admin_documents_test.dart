import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:willakuy_app/data/http_admin_repository.dart';
import 'package:willakuy_app/domain/admin_documents_repository.dart';
import 'package:willakuy_app/domain/admin_repository.dart';
import 'admin_documents_fixtures.dart';

http.Response json(Object value, [int status = 200]) => http.Response(
  jsonEncode(value),
  status,
  headers: {'content-type': 'application/json'},
);
HttpAdminRepository repository(
  Future<http.Response> Function(http.Request) handler,
) => HttpAdminRepository(
  origin: Uri.parse('https://portal.example'),
  client: MockClient(handler),
);
Map<String, Object?> listing({
  int page = 1,
  int total = 1,
  List<Object?>? items,
}) => {
  'pagina': page,
  'tamano': 20,
  'items': items ?? [documentJson()],
  'total': total,
};
void main() {
  test('listado codifica filtros AND, página y solo rutas privadas', () async {
    final result =
        await repository((r) async {
          expect(r.method, 'GET');
          expect(r.followRedirects, false);
          expect(r.url.path, '/api/v1/admin/documentos');
          expect(r.url.queryParameters, {
            'pagina': '2',
            'q': 'N° 4 & resolución',
            'estado': 'por_revisar',
          });
          expect(r.headers.containsKey('Authorization'), false);
          return json(listing(page: 2, total: 21));
        }).listarDocumentos(
          pagina: 2,
          q: ' N° 4 & resolución ',
          estado: 'por_revisar',
        );
    expect(result.page, 2);
    expect(result.hasNext, false);
    expect(result.items.single.publicationId, isNull);
    expect(result.items.single.documentDate, isNull);
  });
  test('filtros vacíos se omiten; listado vacío válido', () async {
    final result = await repository((r) async {
      expect(r.url.queryParameters, {'pagina': '1'});
      return json(listing(total: 0, items: []));
    }).listarDocumentos();
    expect(result.items, isEmpty);
  });
  test(
    'multipart transmite PDF exacto, MIME, CSRF y metadatos; sin fecha inventada',
    () async {
      for (final status in [200, 201]) {
        var calls = 0;
        final result =
            await repository((r) async {
              calls++;
              expect(r.method, 'POST');
              expect(r.followRedirects, false);
              expect(r.url.path, '/api/v1/admin/documentos');
              expect(r.headers['X-CSRF-Token'], adminTestCsrf);
              expect(
                r.headers['content-type'],
                startsWith('multipart/form-data; boundary='),
              );
              final body = utf8.decode(r.bodyBytes);
              expect(
                body,
                contains('name="archivo"; filename="sintetico.pdf"'),
              );
              expect(body, contains('content-type: application/pdf'));
              expect(body, contains('%PDF-1.4\n%%EOF'));
              expect(body, contains('name="titulo"'));
              expect(body, contains('Resolución sintética'));
              expect(body, isNot(contains('fecha_documento')));
              expect(body, isNot(contains('publicado_en')));
              return json(documentJson(), status);
            }).cargarDocumento(
              draft: testDraft,
              pdf: testPdf(),
              csrf: adminTestCsrf,
            );
        expect(result.reused, status == 200);
        expect(calls, 1);
      }
    },
  );
  test(
    'fecha oficial y fuente son campos, nunca descarga del servidor',
    () async {
      await repository((r) async {
        final body = utf8.decode(r.bodyBytes);
        expect(body, contains('2026-11-30'));
        expect(body, contains('https://fuente.example/res.pdf'));
        return json(documentJson(), 201);
      }).cargarDocumento(
        draft: const AdminDocumentDraft(
          title: 't',
          type: 'tipo',
          ugel: 'Huamanga',
          documentDate: '2026-11-30',
          officialUrl: 'https://fuente.example/res.pdf',
        ),
        pdf: testPdf(),
        csrf: adminTestCsrf,
      );
    },
  );
  test(
    'rechaza archivo vacío, falso, demasiado grande y fecha normalizada antes de HTTP',
    () async {
      var calls = 0;
      final r = repository((_) async {
        calls++;
        return json(documentJson());
      });
      for (final pdf in [
        AdminPdf(name: 'x.pdf', bytes: Uint8List(0)),
        AdminPdf(
          name: 'x.pdf',
          bytes: Uint8List.fromList('no es PDF'.codeUnits),
        ),
        AdminPdf(name: 'x.txt', bytes: testPdf().bytes),
        AdminPdf(name: 'x.pdf', bytes: Uint8List(maxAdminPdfBytes + 1)),
      ]) {
        await expectLater(
          r.cargarDocumento(draft: testDraft, pdf: pdf, csrf: adminTestCsrf),
          throwsA(isA<AdminFailure>()),
        );
      }
      for (final date in ['2026-02-30', '2026-13-01', 'hoy']) {
        await expectLater(
          r.cargarDocumento(
            draft: AdminDocumentDraft(
              title: 't',
              type: 'r',
              documentDate: date,
            ),
            pdf: testPdf(),
            csrf: adminTestCsrf,
          ),
          throwsA(isA<AdminFailure>()),
        );
      }
      expect(calls, 0);
    },
  );
  test(
    'error seguro conserva 401/403/409/413/422/429/503/504, sin reintento',
    () async {
      for (final status in [401, 403, 409, 413, 422, 429, 503, 504]) {
        var calls = 0;
        final r = repository((_) async {
          calls++;
          return json({
            'codigo': 'entrada_invalida',
            'id_solicitud': 'req-1',
            'detalle': 'secreto',
          }, status);
        });
        await expectLater(
          r.cargarDocumento(
            draft: testDraft,
            pdf: testPdf(),
            csrf: adminTestCsrf,
          ),
          throwsA(
            isA<AdminFailure>()
                .having((e) => e.status, 'status', status)
                .having((e) => e.solicitud, 'id', 'req-1'),
          ),
        );
        expect(calls, 1);
      }
    },
  );
  test(
    'rechaza esquemas incoherentes, fechas falsas, HTML y redirecciones',
    () async {
      final responses = [
        json({...documentJson(), 'fecha_documento': '2026-02-30'}),
        json({...documentJson(), 'estado_documento': 'inventado'}),
        json({...documentJson(), 'publicacion_id': '/ajeno'}),
        json({...documentJson(), 'estado_ocr': 'borrador'}),
        json({...documentJson()}..remove('publicado_en')),
        http.Response('<html>SPA</html>', 200),
        json([], 200),
        http.Response('', 302, headers: {'location': 'https://ajeno.example'}),
      ];
      for (final response in responses) {
        await expectLater(
          repository((_) async => response).cargarDocumento(
            draft: testDraft,
            pdf: testPdf(),
            csrf: adminTestCsrf,
          ),
          throwsA(isA<AdminFailure>()),
        );
      }
    },
  );
  test('paginación incompatible y documento repetido no se aceptan', () async {
    for (final value in [
      {...listing(), 'tamano': 10},
      {...listing(), 'pagina': 2},
      listing(total: 2),
      listing(total: 2, items: [documentJson(), documentJson()]),
    ]) {
      await expectLater(
        repository((_) async => json(value)).listarDocumentos(),
        throwsA(isA<AdminFailure>()),
      );
    }
  });
  test('fallo de conexión y timeout no generan otro POST', () async {
    for (final error in [
      http.ClientException('privado'),
      TimeoutException('privado'),
    ]) {
      var calls = 0;
      await expectLater(
        repository((_) async {
          calls++;
          throw error;
        }).cargarDocumento(
          draft: testDraft,
          pdf: testPdf(),
          csrf: adminTestCsrf,
        ),
        throwsA(isA<AdminFailure>()),
      );
      expect(calls, 1);
    }
  });
}

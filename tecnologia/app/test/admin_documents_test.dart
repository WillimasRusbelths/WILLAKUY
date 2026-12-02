import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:willakuy_app/app.dart';
import 'package:willakuy_app/domain/admin_documents_repository.dart';
import 'package:willakuy_app/domain/admin_repository.dart';
import 'package:willakuy_app/presentation/admin/admin_access_controller.dart';
import 'package:willakuy_app/presentation/admin/admin_documents_controller.dart';
import 'package:willakuy_app/presentation/admin/admin_documents_panel.dart';
import 'package:willakuy_app/presentation/theme.dart';
import 'admin_documents_fixtures.dart';
import 'fixtures.dart';

class FakeDocuments extends AdminTestAccess
    implements AdminDocumentsRepository {
  int uploads = 0;
  String identity = 'admin-sintetico';
  AdminFailure? accessFailure;
  @override
  Future<AdminSession> consultarSesion() async {
    if (accessFailure != null) throw accessFailure!;
    final s = await super.consultarSesion();
    return AdminSession(
      id: identity,
      correo: s.correo,
      csrf: s.csrf,
      vence: s.vence,
      reautenticar: s.reautenticar,
    );
  }

  AdminFailure? listFailure, uploadFailure;
  Completer<AdminDocumentUpload>? pending;
  AdminDocumentDraft? draft;
  final reads = <(int, String, String?)>[];
  @override
  Future<AdminDocumentList> listarDocumentos({
    int pagina = 1,
    String q = '',
    String? estado,
  }) async {
    reads.add((pagina, q, estado));
    if (listFailure != null) throw listFailure!;
    return AdminDocumentList(
      page: pagina,
      total: 21,
      items: [testDocument(id: 'doc-$pagina')],
    );
  }

  @override
  Future<AdminDocumentUpload> cargarDocumento({
    required AdminDocumentDraft draft,
    required AdminPdf pdf,
    required String csrf,
  }) async {
    uploads++;
    this.draft = draft;
    expect(csrf, adminTestCsrf);
    if (uploadFailure != null) throw uploadFailure!;
    return pending?.future ??
        AdminDocumentUpload(testDocument(), reused: false);
  }
}

Future<void> mount(
  WidgetTester t,
  FakeDocuments r, {
  double width = 1200,
  double scale = 1,
}) async {
  t.view.physicalSize = Size(width, 1100);
  t.view.devicePixelRatio = 1;
  addTearDown(t.view.resetPhysicalSize);
  addTearDown(t.view.resetDevicePixelRatio);
  final access = AdminAccessController(r, clientId: adminTestGoogleId);
  await access.prepare();
  await t.pumpWidget(
    MaterialApp(
      theme: willakuyTheme(),
      home: MediaQuery(
        data: MediaQueryData(textScaler: TextScaler.linear(scale)),
        child: OwnedPanel(access: access, repository: r),
      ),
    ),
  );
  await t.pumpAndSettle();
}

Future<void> click(WidgetTester t, String label) async {
  final target = find.text(label).last;
  await t.ensureVisible(target);
  await t.pumpAndSettle();
  await t.tap(target);
  await t.pumpAndSettle();
}

Future<void> field(WidgetTester t, String key, String value) async {
  final target = find.byKey(ValueKey('admin-$key'));
  await t.ensureVisible(target);
  await t.pumpAndSettle();
  await t.enterText(target, value);
  await t.pump();
}

Future<void> fill(WidgetTester t) async {
  await click(t, 'Nueva publicación');
  await click(t, 'Seleccionar PDF');
  await field(t, 'titulo', 'Resolución sintética');
  await field(t, 'tipo', 'Resolución');
}

void main() {
  test('doble envío concurrente y éxito no permiten duplicación', () async {
    final r = FakeDocuments()..pending = Completer<AdminDocumentUpload>();
    final c = AdminDocumentsController(r);
    addTearDown(c.dispose);
    final f = c.upload(testDraft, testPdf(), adminTestCsrf);
    await c.upload(testDraft, testPdf(), adminTestCsrf);
    expect(r.uploads, 1);
    r.pending!.complete(AdminDocumentUpload(testDocument(), reused: false));
    await f;
    await c.upload(testDraft, testPdf(), adminTestCsrf);
    expect(r.uploads, 1);
  });
  test(
    'timeout conserva resultado incierto y exige confirmación explícita',
    () async {
      final r = FakeDocuments()
        ..uploadFailure = const AdminFailure('conexion_agotada');
      final c = AdminDocumentsController(r);
      addTearDown(c.dispose);
      await c.upload(testDraft, testPdf(), adminTestCsrf);
      expect(c.uncertain, true);
      await c.upload(testDraft, testPdf(), adminTestCsrf);
      expect(r.uploads, 1);
      c.confirmRetry();
      r.uploadFailure = null;
      await c.upload(testDraft, testPdf(), adminTestCsrf);
      expect(r.uploads, 2);
      expect(c.saved, isNotNull);
    },
  );
  test(
    'respuesta tardía de un filtro anterior no reemplaza la página actual',
    () async {
      final r = DelayedDocuments();
      final c = AdminDocumentsController(r);
      addTearDown(c.dispose);
      final first = c.load(q: 'anterior', filters: true);
      await c.load(q: 'actual', filters: true);
      r.first.complete(
        AdminDocumentList(
          page: 1,
          total: 1,
          items: [testDocument(id: 'anterior')],
        ),
      );
      await first;
      expect(c.list!.items.single.id, 'actual');
    },
  );
  testWidgets('escritorio: tabla, fechas Lima, filtros y paginación', (
    t,
  ) async {
    final r = FakeDocuments();
    await mount(t, r);
    expect(find.byType(DataTable), findsOneWidget);
    expect(find.text('Sin verificar'), findsOneWidget);
    expect(find.textContaining('01/12/2026 21:30 (Lima)'), findsOneWidget);
    await click(t, 'Siguiente');
    expect(r.reads.last.$1, 2);
    await t.enterText(find.byType(TextField).first, ' Resolución 4 ');
    await click(t, 'Aplicar filtros');
    expect(r.reads.last, (1, 'Resolución 4', null));
    expect(t.takeException(), isNull);
  });
  testWidgets('navegar al listado conserva campos y PDF seleccionado', (
    t,
  ) async {
    await mount(t, FakeDocuments());
    await fill(t);
    await field(t, 'fecha_documento', '2026-11-30');
    await click(t, 'Volver a documentos');
    await click(t, 'Nueva publicación');
    expect(find.text('sintetico.pdf · 0.0 KiB'), findsOneWidget);
    expect(
      t
          .widget<TextFormField>(find.byKey(const ValueKey('admin-titulo')))
          .controller!
          .text,
      'Resolución sintética',
    );
    expect(
      t
          .widget<TextFormField>(
            find.byKey(const ValueKey('admin-fecha_documento')),
          )
          .controller!
          .text,
      '2026-11-30',
    );
  });
  testWidgets('validación bloquea envío incompleto y fecha imposible', (
    t,
  ) async {
    final r = FakeDocuments();
    await mount(t, r);
    await click(t, 'Nueva publicación');
    await click(t, 'Guardar borrador');
    expect(r.uploads, 0);
    expect(find.text('Selecciona un archivo PDF.'), findsOneWidget);
    await click(t, 'Seleccionar PDF');
    await field(t, 'titulo', 't');
    await field(t, 'tipo', 'r');
    await field(t, 'fecha_documento', '2026-02-30');
    await click(t, 'Guardar borrador');
    expect(r.uploads, 0);
    expect(find.textContaining('Escribe una fecha válida'), findsOneWidget);
  });
  testWidgets('409 conserva formulario y éxito confirmado impide otro envío', (
    t,
  ) async {
    final r = FakeDocuments()
      ..uploadFailure = const AdminFailure(
        'duplicado_incompatible',
        status: 409,
      );
    await mount(t, r);
    await fill(t);
    await click(t, 'Guardar borrador');
    expect(r.uploads, 1);
    expect(find.textContaining('entran en conflicto'), findsOneWidget);
    expect(
      t
          .widget<TextFormField>(find.byKey(const ValueKey('admin-titulo')))
          .controller!
          .text,
      'Resolución sintética',
    );
    r.uploadFailure = null;
    await click(t, 'Guardar borrador');
    expect(find.text('Borrador guardado'), findsOneWidget);
    expect(find.text('Guardar borrador'), findsNothing);
    expect(r.draft!.fields.containsKey('fecha_documento'), false);
    await click(t, 'Cargar otro PDF');
    expect(find.text('Seleccionar PDF'), findsOneWidget);
  });
  testWidgets('503 no reenvía y permite revisar listado antes de confirmar', (
    t,
  ) async {
    final r = FakeDocuments()
      ..uploadFailure = const AdminFailure(
        'servicio_no_disponible',
        status: 503,
      );
    await mount(t, r);
    await fill(t);
    await click(t, 'Guardar borrador');
    expect(r.uploads, 1);
    expect(
      find.textContaining('No se reenviará automáticamente'),
      findsOneWidget,
    );
    await click(t, 'Volver a documentos');
    await click(t, 'Nueva publicación');
    await click(t, 'Revisé el listado; habilitar reintento');
    await click(t, 'Cancelar');
    expect(r.uploads, 1);
    await click(t, 'Revisé el listado; habilitar reintento');
    await click(t, 'Confirmar reintento');
    r.uploadFailure = null;
    await click(t, 'Guardar borrador');
    expect(r.uploads, 2);
  });
  for (final width in [320.0, 390.0]) {
    testWidgets(
      'móvil $width y escala 1.6: tarjetas y formulario sin overflow',
      (t) async {
        await mount(t, FakeDocuments(), width: width, scale: 1.6);
        expect(find.byType(DataTable), findsNothing);
        expect(t.takeException(), isNull);
        await fill(t);
        await click(t, 'Guardar borrador');
        expect(find.text('Borrador guardado'), findsOneWidget);
        expect(t.takeException(), isNull);
      },
    );
  }
  testWidgets(
    'volver al navegador conserva formulario; otra identidad lo descarta',
    (t) async {
      final r = FakeDocuments();
      await t.pumpWidget(
        WillakuyApp(
          repository: FakeRepository(),
          administracion: r,
          googleClientId: adminTestGoogleId,
          initialRoute: '/admin',
        ),
      );
      await t.pumpAndSettle();
      await click(t, 'Nueva publicación');
      await field(t, 'titulo', 'Borrador privado');
      t.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
      t.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
      await t.pumpAndSettle();
      expect(
        t
            .widget<TextFormField>(find.byKey(const ValueKey('admin-titulo')))
            .controller!
            .text,
        'Borrador privado',
      );
      r.identity = 'otro-admin';
      t.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
      t.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
      await t.pumpAndSettle();
      expect(find.byKey(const ValueKey('admin-titulo')), findsNothing);
      await click(t, 'Nueva publicación');
      expect(
        t
            .widget<TextFormField>(find.byKey(const ValueKey('admin-titulo')))
            .controller!
            .text,
        isEmpty,
      );
    },
  );
  test(
    'revalidación sin conexión conserva sesión; revocación la elimina',
    () async {
      final r = FakeDocuments();
      final c = AdminAccessController(r, clientId: adminTestGoogleId);
      addTearDown(c.dispose);
      await c.prepare();
      r.accessFailure = const AdminFailure('conexion_no_disponible');
      await c.refreshSession();
      expect(c.state, AdminAccessState.authorized);
      expect(c.session, isNotNull);
      r.accessFailure = const AdminFailure('acceso_denegado', status: 403);
      await c.refreshSession();
      expect(c.state, AdminAccessState.denied);
      expect(c.session, isNull);
    },
  );
  for (final status in [401, 403]) {
    testWidgets(
      '$status elimina el panel y vuelve al acceso sin exponer borrador',
      (t) async {
        final r = FakeDocuments()
          ..listFailure = AdminFailure(
            status == 401 ? 'sesion_vencida' : 'acceso_denegado',
            status: status,
          );
        await t.pumpWidget(
          WillakuyApp(
            repository: FakeRepository(),
            administracion: r,
            googleClientId: adminTestGoogleId,
            initialRoute: '/admin',
          ),
        );
        await t.pumpAndSettle();
        expect(find.byType(AdminDocumentsPanel), findsNothing);
        expect(find.text('Guardar borrador'), findsNothing);
        expect(
          find.textContaining(
            status == 401
                ? 'Tu sesión ha vencido'
                : 'Tu cuenta no tiene acceso',
          ),
          findsOneWidget,
        );
      },
    );
  }
}

class DelayedDocuments extends FakeDocuments {
  final first = Completer<AdminDocumentList>();
  @override
  Future<AdminDocumentList> listarDocumentos({
    int pagina = 1,
    String q = '',
    String? estado,
  }) async => q == 'anterior'
      ? first.future
      : AdminDocumentList(page: 1, total: 1, items: [testDocument(id: q)]);
}

class OwnedPanel extends StatefulWidget {
  const OwnedPanel({super.key, required this.access, required this.repository});
  final AdminAccessController access;
  final FakeDocuments repository;
  @override
  State<OwnedPanel> createState() => _OwnedPanelState();
}

class _OwnedPanelState extends State<OwnedPanel> {
  @override
  void dispose() {
    widget.access.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AdminDocumentsPanel(
    access: widget.access,
    repository: widget.repository,
    onPortal: () {},
    pickPdf: () async => testPdf(),
  );
}

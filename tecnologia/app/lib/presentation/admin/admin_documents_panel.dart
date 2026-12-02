import 'package:flutter/material.dart';
import '../../data/admin_pdf_picker.dart';
import '../../domain/admin_documents_repository.dart';
import '../../domain/admin_repository.dart';
import '../../domain/admin_review_repository.dart';
import '../../domain/admin_team_repository.dart';
import 'admin_review_panel.dart';
import '../theme.dart';
import 'admin_access_controller.dart';
import 'admin_documents_controller.dart';
import 'admin_team_panel.dart';
import 'google_button.dart';

/// ADM-12: consulta administrativa y carga privada. Publicación corresponde a ADM-13.
class AdminDocumentsPanel extends StatefulWidget {
  const AdminDocumentsPanel({
    super.key,
    required this.access,
    required this.repository,
    required this.onPortal,
    this.pickPdf = seleccionarPdfAdministrativo,
    this.googleButton = googleIdentityButton,
  });
  final AdminAccessController access;
  final AdminDocumentsRepository repository;
  final VoidCallback onPortal;
  final AdminPdfPicker pickPdf;
  final AdminGoogleButtonBuilder googleButton;
  @override
  State<AdminDocumentsPanel> createState() => _AdminDocumentsPanelState();
}

class _AdminDocumentsPanelState extends State<AdminDocumentsPanel> {
  late final AdminDocumentsController _c;
  final _search = TextEditingController();
  final _title = TextEditingController(), _type = TextEditingController();
  final _ugel = TextEditingController(), _date = TextEditingController();
  final _source = TextEditingController();
  final _form = GlobalKey<FormState>();
  final _scroll = ScrollController();
  String? _filter, _reviewId;
  bool? _teamHistory;
  AdminTeamRepository? get _teamRepository {
    final repository = widget.access.repository;
    return repository is AdminTeamRepository ? repository as AdminTeamRepository : null;
  }

  void _showTeam(bool history) {
    if (_scroll.hasClients) _scroll.jumpTo(0);
    setState(() => _teamHistory = history);
  }

  AdminReviewRepository? get _reviewRepository {
    final repository = widget.repository;
    return repository is AdminReviewRepository ? repository as AdminReviewRepository : null;
  }

  void _openReview(AdminDocument document) {
    if (_locked || _reviewRepository == null) return;
    if (_scroll.hasClients) _scroll.jumpTo(0);
    setState(() => _reviewId = document.id);
  }
  AdminPdf? _pdf;
  String? _pdfError;
  bool _new = false, _picking = false;
  @override
  void initState() {
    super.initState();
    _c = AdminDocumentsController(widget.repository);
    _c.addListener(_checkAccess);
    _c.load();
  }

  void _checkAccess() {
    final error = _c.uploadError ?? _c.listError;
    if (error != null && {401, 403}.contains(error.status)) {
      widget.access.rejectAccess(error);
    }
  }

  @override
  void dispose() {
    _c.removeListener(_checkAccess);
    _c.dispose();
    for (final text in [_search, _title, _type, _ugel, _date, _source]) {
      text.dispose();
    }
    _scroll.dispose();
    super.dispose();
  }

  bool get _locked => _c.uploading || _c.uncertain;
  void _showList() {
    setState(() { _new = false; _reviewId = null; });
    _c.load();
  }

  Future<void> _pick() async {
    if (_locked || _picking) return;
    setState(() {
      _picking = true;
      _pdfError = null;
    });
    try {
      final pdf = await widget.pickPdf();
      if (!mounted) return;
      if (pdf != null) {
        pdf.validate();
        setState(() => _pdf = pdf);
      }
    } catch (e) {
      if (mounted) {
        setState(
          () => _pdfError = e is AdminFailure
              ? adminDocumentsError(e)
              : 'No pudimos leer el archivo. Vuelve a seleccionarlo.',
        );
      }
    } finally {
      if (mounted) setState(() => _picking = false);
    }
  }

  void _submit() {
    if (_locked || _picking || _c.saved != null) return;
    final valid = _form.currentState!.validate();
    if (_pdf == null) setState(() => _pdfError = 'Selecciona un archivo PDF.');
    if (!valid || _pdf == null) return;
    final session = widget.access.session;
    if (session == null || widget.access.state != AdminAccessState.authorized) {
      return;
    }
    _c.upload(
      AdminDocumentDraft(
        title: _title.text,
        type: _type.text,
        ugel: _ugel.text,
        documentDate: _date.text,
        officialUrl: _source.text,
      ),
      _pdf!,
      session.csrf,
    );
  }

  Future<void> _retryUncertain() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Confirmar nuevo envío'),
        content: const Text(
          'La carga anterior podría haberse guardado. Revisa Documentos primero. ¿Confirmas que necesitas volver a enviar este mismo PDF y sus datos?',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Cancelar'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Confirmar reintento'),
          ),
        ],
      ),
    );
    if (confirmed == true && mounted) _c.confirmRetry();
  }

  void _clearDraft() {
    _form.currentState?.reset();
    for (final text in [_title, _type, _ugel, _date, _source]) {
      text.clear();
    }
    setState(() {
      _pdf = null;
      _pdfError = null;
    });
    _c.newDraft();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: _c,
    builder: (context, _) => Scaffold(
      backgroundColor: WillakuyColors.background,
      appBar: AppBar(
        title: const Text('Administración'),
        actions: [
          IconButton(
            tooltip: 'Ver portal público',
            onPressed: _c.uploading || widget.access.reauthenticating ? null : widget.onPortal,
            icon: const Icon(Icons.open_in_new),
          ),
          IconButton(
            tooltip: 'Cerrar sesión',
            onPressed: widget.access.closing || widget.access.reauthenticating || _c.uploading
                ? null
                : () async {
                    if (await widget.access.logout() && mounted) {
                      widget.onPortal();
                    }
                  },
            icon: const Icon(Icons.logout),
          ),
        ],
      ),
      body: SafeArea(
        child: Align(
          alignment: Alignment.topCenter,
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 1200),
            child: SingleChildScrollView(
              controller: _scroll,
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Wrap(
                    spacing: 12,
                    runSpacing: 8,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      const Icon(
                        Icons.verified_user_outlined,
                        color: WillakuyColors.steel,
                      ),
                      Semantics(
                        container: true,
                        header: true,
                        child: const Text(
                          'Sesión administrativa activa',
                          style: TextStyle(fontWeight: FontWeight.w700),
                        ),
                      ),
                      Semantics(
                        container: true,
                        child: Text(widget.access.session!.correo),
                      ),
                    ],
                  ),
                  if (widget.access.message != null)
                    _notice(widget.access.message!),
                  const SizedBox(height: 24),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: [
                      TextButton.icon(
                        onPressed: !widget.access.reauthenticating &&
                            (_teamHistory != null || _reviewId == null)
                            ? _showList : null,
                        icon: const Icon(Icons.folder_outlined),
                        label: const Text('Documentos'),
                      ),
                      if (_teamRepository != null) ...[
                        TextButton.icon(
                          onPressed: _c.uploading || widget.access.reauthenticating ||
                                  _teamHistory == false
                              ? null : () => _showTeam(false),
                          icon: const Icon(Icons.manage_accounts_outlined),
                          label: const Text('Administradores'),
                        ),
                        TextButton.icon(
                          onPressed: _c.uploading || widget.access.reauthenticating ||
                                  _teamHistory == true
                              ? null : () => _showTeam(true),
                          icon: const Icon(Icons.history),
                          label: const Text('Historial'),
                        ),
                      ],
                      if (_new && _reviewId == null && _teamHistory == null) const Chip(label: Text('Nueva publicación')),
                    ],
                  ),
                  const SizedBox(height: 20),
                  if (_teamHistory case final history?)
                    AdminTeamPanel(
                      key: ValueKey(history),
                      access: widget.access,
                      repository: _teamRepository!,
                      history: history,
                      googleButton: widget.googleButton,
                    )
                  else if (_reviewId != null)
                    AdminReviewPanel(key: ValueKey(_reviewId), repository: _reviewRepository!,
                      access: widget.access, documentId: _reviewId!, onBack: _showList)
                  else if (_new) _newPublication() else _documents(),
                ],
              ),
            ),
          ),
        ),
      ),
    ),
  );
  Widget _notice(String text, {bool error = false}) => Semantics(
    liveRegion: true,
    child: Container(
      margin: const EdgeInsets.symmetric(vertical: 12),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: error ? const Color(0xFFFFF2EF) : WillakuyColors.pale,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Text(text, style: const TextStyle(height: 1.5)),
    ),
  );
  Widget _documents() => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Wrap(
        alignment: WrapAlignment.spaceBetween,
        crossAxisAlignment: WrapCrossAlignment.center,
        spacing: 16,
        runSpacing: 16,
        children: [
          const Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Documentos',
                style: TextStyle(fontSize: 30, fontWeight: FontWeight.w700),
              ),
              SizedBox(height: 8),
              Text('Gestiona borradores y publicaciones del portal.'),
            ],
          ),
          FilledButton.icon(
            onPressed: () => setState(() => _new = true),
            icon: const Icon(Icons.add),
            label: const Text('Nueva publicación'),
          ),
        ],
      ),
      const SizedBox(height: 24),
      Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: LayoutBuilder(
            builder: (context, size) {
              final search = TextField(
                controller: _search,
                decoration: const InputDecoration(
                  labelText: 'Buscar documentos',
                  hintText: 'Título o número',
                  prefixIcon: Icon(Icons.search),
                ),
                onSubmitted: (_) => _applyFilters(),
              );
              final filter = DropdownButtonFormField<String>(
                initialValue: _filter ?? '',
                isExpanded: true,
                decoration: const InputDecoration(labelText: 'Estado'),
                items: [
                  const DropdownMenuItem(
                    value: '',
                    child: Text('Todos los estados'),
                  ),
                  ...adminDocumentStates.entries.map(
                    (e) => DropdownMenuItem(value: e.key, child: Text(e.value)),
                  ),
                ],
                onChanged: (value) =>
                    setState(() => _filter = value == '' ? null : value),
              );
              final button = FilledButton(
                onPressed: _applyFilters,
                child: const Text('Aplicar filtros'),
              );
              return size.maxWidth >= 750
                  ? Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(child: search),
                        const SizedBox(width: 12),
                        SizedBox(width: 220, child: filter),
                        const SizedBox(width: 12),
                        button,
                      ],
                    )
                  : Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        search,
                        const SizedBox(height: 12),
                        filter,
                        const SizedBox(height: 12),
                        button,
                      ],
                    );
            },
          ),
        ),
      ),
      const SizedBox(height: 16),
      if (_c.loading)
        const Center(
          child: Padding(
            padding: EdgeInsets.all(32),
            child: CircularProgressIndicator(),
          ),
        )
      else if (_c.listError != null) ...[
        _notice(adminDocumentsError(_c.listError!), error: true),
        Align(
          alignment: Alignment.centerLeft,
          child: OutlinedButton(
            onPressed: () => _c.load(),
            child: const Text('Reintentar listado'),
          ),
        ),
      ] else if (_c.list != null) ...[
        Text(
          '${_c.list!.total} documentos · 20 por página',
          style: const TextStyle(color: WillakuyColors.muted),
        ),
        const SizedBox(height: 12),
        if (_c.list!.items.isEmpty)
          Card(
            child: Padding(
              padding: const EdgeInsets.all(32),
              child: Column(
                children: [
                  const Icon(
                    Icons.folder_open,
                    size: 40,
                    color: WillakuyColors.steel,
                  ),
                  const SizedBox(height: 16),
                  Text(
                    _c.query.isEmpty && _c.state == null
                        ? 'Todavía no hay documentos.'
                        : 'No hay documentos con estos filtros.',
                  ),
                ],
              ),
            ),
          )
        else
          LayoutBuilder(
            builder: (context, size) => size.maxWidth >= 900
                ? _table(_c.list!.items)
                : Column(children: _c.list!.items.map(_documentCard).toList()),
          ),
        const SizedBox(height: 16),
        Wrap(
          spacing: 12,
          runSpacing: 12,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            OutlinedButton(
              onPressed: _c.page > 1
                  ? () => _c.load(pagina: _c.page - 1)
                  : null,
              child: const Text('Anterior'),
            ),
            Text('Página ${_c.page}'),
            OutlinedButton(
              onPressed: _c.list!.hasNext
                  ? () => _c.load(pagina: _c.page + 1)
                  : null,
              child: const Text('Siguiente'),
            ),
          ],
        ),
      ],
    ],
  );
  void _applyFilters() =>
      _c.load(pagina: 1, q: _search.text, estado: _filter, filters: true);
  Widget _state(AdminDocument d) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
    decoration: BoxDecoration(
      color: d.state == 'publicado'
          ? const Color(0xFFE4F1E9)
          : WillakuyColors.pale,
      borderRadius: BorderRadius.circular(8),
    ),
    child: Text(adminDocumentStates[d.state]!),
  );
  String _instant(DateTime? value) {
    if (value == null) return 'Sin publicar';
    final d = value.toUtc().subtract(const Duration(hours: 5));
    String two(int n) => '$n'.padLeft(2, '0');
    return '${two(d.day)}/${two(d.month)}/${d.year} ${two(d.hour)}:${two(d.minute)} (Lima)';
  }

  Widget _table(List<AdminDocument> items) => Card(
    child: SingleChildScrollView(
      scrollDirection: Axis.horizontal,
      child: DataTable(
        columnSpacing: 24,
        dataRowMinHeight: 92,
        dataRowMaxHeight: 120,
        columns: [
          const DataColumn(label: Text('Documento')),
          const DataColumn(label: Text('Estado')),
          const DataColumn(label: Text('OCR')),
          const DataColumn(label: Text('Fecha del documento')),
          const DataColumn(label: Text('Carga / publicación')),
          if (_reviewRepository != null) const DataColumn(label: Text('Revisión')),
        ],
        rows: items
            .map(
              (d) => DataRow(
                cells: [
                  DataCell(
                    SizedBox(
                      width: 260,
                      child: Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            d.title,
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(fontWeight: FontWeight.w700),
                          ),
                          Text(
                            '${d.type} · ${d.ugel ?? 'Sin UGEL'}',
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                          ),
                          Text(
                            d.id,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              fontSize: 12,
                              color: WillakuyColors.muted,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                  DataCell(_state(d)),
                  DataCell(Text(adminOcrStates[d.ocrState] ?? 'Sin iniciar')),
                  DataCell(Text(d.documentDate ?? 'Sin verificar')),
                  DataCell(
                    Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('Carga: ${_instant(d.loadedAt)}'),
                        Text('Publicación: ${_instant(d.publishedAt)}'),
                      ],
                    ),
                  ),
                  if (_reviewRepository != null) DataCell(_reviewButton(d)),
                ],
              ),
            )
            .toList(),
      ),
    ),
  );
  Widget _reviewButton(AdminDocument d) => TextButton.icon(
    onPressed: _locked ? null : () => _openReview(d),
    icon: const Icon(Icons.rate_review_outlined), label: const Text('Revisar documento'),
  );

  Widget _documentCard(AdminDocument d) => Card(
    child: Padding(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            d.title,
            style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 8),
          Text('${d.type} · ${d.ugel ?? 'Sin UGEL'}'),
          const SizedBox(height: 12),
          Wrap(
            spacing: 12,
            runSpacing: 8,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              _state(d),
              Text('OCR: ${adminOcrStates[d.ocrState] ?? 'Sin iniciar'}'),
            ],
          ),
          const SizedBox(height: 12),
          Text('Fecha del documento: ${d.documentDate ?? 'Sin verificar'}'),
          Text('Carga: ${_instant(d.loadedAt)}'),
          Text('Publicación: ${_instant(d.publishedAt)}'),
          const SizedBox(height: 8),
          SelectableText('ID: ${d.id}', style: const TextStyle(fontSize: 12)),
          if (_reviewRepository != null) Align(alignment: Alignment.centerLeft, child: _reviewButton(d)),
        ],
      ),
    ),
  );
  Widget _newPublication() {
    final saved = _c.saved;
    if (saved != null) {
      return Card(
        child: Padding(
          padding: const EdgeInsets.all(28),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Icon(
                Icons.check_circle_outline,
                size: 40,
                color: WillakuyColors.steel,
              ),
              const SizedBox(height: 16),
              Text(
                saved.reused
                    ? 'Documento existente recuperado'
                    : 'Borrador guardado',
                style: const TextStyle(
                  fontSize: 26,
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(height: 12),
              Text(saved.document.title),
              SelectableText('ID: ${saved.document.id}'),
              const SizedBox(height: 12),
              _state(saved.document),
              _notice(
                saved.reused
                    ? 'El servidor reconoció este documento. No se ha creado otra carga.'
                    : 'El PDF se ha guardado como borrador privado. Aún requiere extracción, revisión y publicación.',
              ),
              Wrap(
                spacing: 12,
                runSpacing: 12,
                children: [
                  FilledButton(
                    onPressed: _showList,
                    child: const Text('Ver documentos'),
                  ),
                  if (_reviewRepository != null) _reviewButton(saved.document),
                  OutlinedButton(
                    onPressed: _clearDraft,
                    child: const Text('Cargar otro PDF'),
                  ),
                ],
              ),
            ],
          ),
        ),
      );
    }
    return Form(
      key: _form,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Text(
            'Nueva publicación',
            style: TextStyle(fontSize: 30, fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 8),
          const Text(
            'Primero guarda el PDF y sus datos como borrador privado.',
          ),
          const SizedBox(height: 24),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(24),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Text(
                    '1. Archivo PDF',
                    style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700),
                  ),
                  const SizedBox(height: 12),
                  const Text(
                    'Hasta 10 MiB · de 1 a 20 páginas · sin contraseña.',
                  ),
                  const SizedBox(height: 16),
                  OutlinedButton.icon(
                    onPressed: _locked || _picking ? null : _pick,
                    icon: const Icon(Icons.upload_file),
                    label: Text(
                      _picking
                          ? 'Seleccionando…'
                          : _pdf == null
                          ? 'Seleccionar PDF'
                          : 'Cambiar PDF',
                    ),
                  ),
                  if (_pdf != null)
                    Padding(
                      padding: const EdgeInsets.only(top: 12),
                      child: Text(
                        '${_pdf!.name} · ${(_pdf!.bytes.length / 1024).toStringAsFixed(1)} KiB',
                      ),
                    ),
                  if (_pdfError != null) _notice(_pdfError!, error: true),
                  const SizedBox(height: 28),
                  const Text(
                    '2. Datos del documento',
                    style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700),
                  ),
                  const SizedBox(height: 16),
                  _field(_title, 'Título *', 'titulo', required: true),
                  _field(
                    _type,
                    'Tipo de documento *',
                    'tipo',
                    required: true,
                    hint: 'Por ejemplo: resolución, cronograma o comunicado',
                  ),
                  _field(_ugel, 'UGEL (opcional)', 'ugel'),
                  _field(
                    _date,
                    'Fecha oficial',
                    'fecha_documento',
                    hint: 'AAAA-MM-DD (opcional)',
                    validator: (v) =>
                        v == null ||
                            v.trim().isEmpty ||
                            validAdminDate(v.trim())
                        ? null
                        : 'Escribe una fecha válida: AAAA-MM-DD.',
                  ),
                  const Padding(
                    padding: EdgeInsets.only(bottom: 16),
                    child: Text(
                      'Si aún no verificaste la fecha del PDF, déjala vacía. Se necesitará antes de publicar.',
                      style: TextStyle(color: WillakuyColors.muted),
                    ),
                  ),
                  _field(
                    _source,
                    'Fuente oficial',
                    'fuente_oficial_url',
                    hint: 'https://… (opcional)',
                    validator: (v) =>
                        v == null ||
                            v.trim().isEmpty ||
                            validOfficialUrl(v.trim())
                        ? null
                        : 'Escribe un enlace HTTP o HTTPS válido.',
                  ),
                  const Text(
                    'La fecha de carga se registra automáticamente y no reemplaza la fecha oficial.',
                    style: TextStyle(color: WillakuyColors.muted),
                  ),
                ],
              ),
            ),
          ),
          if (_c.uploadError != null)
            _notice(adminDocumentsError(_c.uploadError!), error: true),
          if (_c.uncertain) ...[
            _notice(
              'No sabemos si el servidor terminó de guardar el PDF. No se reenviará automáticamente. Revisa Documentos antes de confirmar otro envío.',
            ),
            OutlinedButton(
              onPressed: _retryUncertain,
              child: const Text('Revisé el listado; habilitar reintento'),
            ),
          ],
          const SizedBox(height: 20),
          Wrap(
            spacing: 12,
            runSpacing: 12,
            children: [
              FilledButton.icon(
                onPressed: _locked || _picking ? null : _submit,
                icon: _c.uploading
                    ? const SizedBox(
                        width: 18,
                        height: 18,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.save_outlined),
                label: Text(
                  _c.uploading ? 'Guardando borrador…' : 'Guardar borrador',
                ),
              ),
              OutlinedButton(
                onPressed: _showList,
                child: const Text('Volver a documentos'),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _field(
    TextEditingController controller,
    String label,
    String key, {
    bool required = false,
    String? hint,
    FormFieldValidator<String>? validator,
  }) => Padding(
    padding: const EdgeInsets.only(bottom: 16),
    child: TextFormField(
      key: ValueKey('admin-$key'),
      controller: controller,
      enabled: !_locked,
      decoration: InputDecoration(labelText: label, hintText: hint),
      validator:
          validator ??
          (value) => required && (value == null || value.trim().isEmpty)
              ? 'Completa este campo.'
              : null,
    ),
  );
}

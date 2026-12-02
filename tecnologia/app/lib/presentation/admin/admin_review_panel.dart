import 'dart:typed_data';

import 'package:flutter/material.dart';

import '../../domain/admin_documents_repository.dart';
import '../../domain/admin_repository.dart';
import '../../domain/admin_review_repository.dart';
import 'admin_access_controller.dart';
import 'admin_review_pdf.dart';

enum _Action { edit, ocr, publish, withdraw }

class AdminReviewPanel extends StatefulWidget {
  const AdminReviewPanel({
    super.key,
    required this.repository,
    required this.access,
    required this.documentId,
    required this.onBack,
  });
  final AdminReviewRepository repository;
  final AdminAccessController access;
  final String documentId;
  final VoidCallback onBack;

  @override
  State<AdminReviewPanel> createState() => _AdminReviewPanelState();
}

class _AdminReviewPanelState extends State<AdminReviewPanel> {
  AdminReviewDocument? _detail;
  AdminReviewVersion? _version;
  AdminOcrAttempt? _attempt;
  Uint8List? _pdf;
  List<AdminReviewPage> _pages = [];
  final _approved = <int>{};
  final _input = TextEditingController();
  final _related = TextEditingController();
  final _confirmationKey = GlobalKey();
  int _page = 1;
  bool _busy = false, _showPdf = true, _refreshRequired = false;
  bool _unknownOcr = false, _checkedUnknown = false;
  String? _attemptId, _notice, _pdfError, _pagesError, _inputError;
  _Action? _action;

  AdminReviewRepository get _repo => widget.repository;
  String get _id => widget.documentId;
  AdminReviewPage? get _current => _pages.where((p) => p.number == _page).firstOrNull;
  bool get _uncertain => _unknownOcr || (_attempt?.uncertain ?? false);

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) _refresh();
    });
  }

  @override
  void dispose() {
    _input.dispose();
    _related.dispose();
    super.dispose();
  }

  bool _authorizationFailure(AdminFailure failure) {
    if (failure.status != 401 && failure.status != 403) return false;
    widget.access.rejectAccess(failure);
    return true;
  }

  String _problem(AdminFailure failure) => switch (failure.status) {
    409 => 'Los datos cambiaron o hay una operación en curso. Actualiza el estado.',
    429 => 'El proveedor alcanzó un límite temporal. Consulta el estado del OCR.',
    404 || 405 => 'La operación aún no está disponible para este documento.',
    422 => 'El servidor rechazó los datos. Revisa la versión, las páginas y los campos.',
    _ => 'No pudimos confirmar la operación. Actualiza el estado antes de repetirla.',
  };

  Future<void> _run(Future<void> Function() operation,
      {bool mutation = false}) async {
    if (_busy || widget.access.closing || widget.access.session == null ||
        widget.access.state != AdminAccessState.authorized) {
      return;
    }
    setState(() { _busy = true; _notice = null; });
    try {
      await operation();
    } on AdminFailure catch (failure) {
      if (!mounted || _authorizationFailure(failure)) return;
      _notice = _problem(failure);
      if (mutation && (failure.status == null || failure.status == 409 ||
          failure.status! >= 500)) {
        _refreshRequired = true;
        _action = null;
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _refresh() => _run(_load);

  Future<void> _load() async {
    final detail = await _repo.reviewDocument(_id);
    if (!mounted) return;
    final oldHash = _version?.hash;
    final version = detail.versions.where((v) => v.hash == oldHash).firstOrNull ??
        (detail.versions.length == 1 ? detail.versions.single : null);
    if (_detail?.document.revision != detail.document.revision) _approved.clear();
    _detail = detail;
    if (version == null) {
      _version = null;
      _pdf = null;
      _pages = [];
      _approved.clear();
      _refreshRequired = false;
      _unknownOcr = false;
      _attemptId = null;
      _attempt = null;
      return;
    }
    final attemptId = oldHash == version.hash ? _attemptId : null;
    final latest = attemptId == null
        ? version.attempt
        : await _repo.reviewAttempt(_id, version.hash, attemptId);
    if (!mounted) return;
    _attempt = latest;
    if (latest != null) {
      _unknownOcr = false;
      _attemptId = null;
    } else if (_unknownOcr) {
      _checkedUnknown = true;
    }
    await _readVersion(version);
    _refreshRequired = _pagesError != null;
  }

  Future<void> _readPdf(AdminReviewVersion version) async {
    try {
      final bytes = await _repo.reviewPdf(_id, version.hash);
      if (mounted) _pdf = bytes;
    } on AdminFailure catch (e) {
      if (mounted && !_authorizationFailure(e)) _pdfError = _problem(e);
    }
  }

  Future<void> _readPages(AdminReviewVersion version) async {
    try {
      final pages = await _repo.reviewPages(_id, version.hash);
      if (!mounted) return;
      if (pages.any((p) => p.number > version.pageCount)) {
        throw const AdminFailure('respuesta_invalida');
      }
      _pages = pages;
      _approved.retainAll(pages.where((p) => p.text.trim().isNotEmpty).map((p) => p.number));
    } on AdminFailure catch (e) {
      if (mounted && !_authorizationFailure(e)) _pagesError = _problem(e);
    }
  }

  Future<void> _readVersion(AdminReviewVersion version) async {
    if (_version?.hash != version.hash) {
      _page = 1;
      _pdf = null;
      _approved.clear();
      _related.clear();
    }
    _version = version;
    _pages = [];
    _pdfError = null;
    _pagesError = null;
    await Future.wait([
      if (_pdf == null) _readPdf(version),
      if (_attempt?.state == 'completado') _readPages(version),
    ]);
  }

  Future<void> _selectVersion(AdminReviewVersion version) => _run(() async {
    _attempt = version.attempt;
    _attemptId = null;
    _unknownOcr = false;
    _checkedUnknown = false;
    await _readVersion(version);
    _refreshRequired = _pagesError != null;
  });

  bool get _canStart {
    if (_version == null || _refreshRequired || _attemptId != null) return false;
    if (_unknownOcr) return _checkedUnknown && _attempt == null;
    final attempt = _attempt;
    return attempt == null ||
        (!attempt.running && attempt.state != 'completado' && attempt.canRetry);
  }

  bool get _canPublish =>
      !_refreshRequired && _pdf != null && _approved.isNotEmpty &&
      _detail?.document.documentDate != null && _attempt?.state == 'completado' &&
      _pages.length == _version?.pageCount;

  void _request(_Action action) {
    setState(() {
      _action = action;
      _inputError = null;
      _input.text = action == _Action.edit ? _current!.text : '';
    });
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final target = _confirmationKey.currentContext;
      if (mounted && target != null) Scrollable.ensureVisible(target);
    });
  }

  Future<void> _submit() async {
    final action = _action;
    final document = _detail?.document;
    final version = _version;
    final session = widget.access.session;
    if (_busy || action == null || document == null || session == null ||
        _refreshRequired) {
      return;
    }
    final value = _input.text;
    final related = _related.text.split(RegExp(r'[,\s]+'))
        .where((s) => s.isNotEmpty).toList();
    if (action == _Action.withdraw &&
        (value.trim().isEmpty || value.trim().length > 500)) {
      setState(() => _inputError = 'Escribe un motivo de 1 a 500 caracteres.');
      return;
    }
    if (action == _Action.publish && (related.toSet().length != related.length ||
        related.any((id) => !validReviewId(id)))) {
      setState(() => _inputError = 'Usa identificadores válidos y sin repetir.');
      return;
    }
    if (action == _Action.ocr && !_canStart) return;
    if (action == _Action.publish && !_canPublish) return;
    await _run(() async {
      String result;
      switch (action) {
        case _Action.edit:
          await _repo.saveReviewPage(_id, version!.hash, _current!, value, session.csrf);
          result = 'Corrección guardada.';
        case _Action.ocr:
          try {
            await _repo.startReviewOcr(_id, version!.hash, session.csrf,
                confirmUncertain: _uncertain);
          } on AdminFailure catch (e) {
            if (mounted && (e.status == null || e.status == 409 || (e.status ?? 0) >= 500)) {
              _unknownOcr = true;
              _checkedUnknown = false;
              _attemptId = e.intentoId;
            }
            rethrow;
          }
          _unknownOcr = false;
          _checkedUnknown = false;
          _attemptId = null;
          result = 'Intento de OCR registrado.';
        case _Action.publish:
          await _repo.publishReview(document, version!, approved: Set.of(_approved),
              related: related, csrf: session.csrf);
          result = 'Publicación confirmada.';
        case _Action.withdraw:
          await _repo.withdrawReview(document, value, session.csrf);
          result = 'Retiro confirmado.';
      }
      if (!mounted) return;
      _action = null;
      _approved.clear();
      _refreshRequired = true;
      await _load();
      if (mounted) _notice = result;
    }, mutation: true);
  }

  @override
  Widget build(BuildContext context) {
    final detail = _detail;
    final document = detail?.document;
    final version = _version;
    final locked = _busy || _action != null;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Align(alignment: Alignment.centerLeft, child: TextButton.icon(
          onPressed: _busy ? null : widget.onBack,
          icon: const Icon(Icons.arrow_back), label: const Text('Volver a documentos'),
        )),
        Text('Revisión documental', style: Theme.of(context).textTheme.headlineSmall),
        if (document != null) ...[
          Text(document.title, style: Theme.of(context).textTheme.titleLarge),
          Text(adminDocumentStates[document.state]!),
        ],
        if (_busy) const LinearProgressIndicator(),
        if (_notice != null) Semantics(liveRegion: true, child: Text(_notice!)),
        if (_refreshRequired) const Text('Actualiza el estado antes de continuar.'),
        if (_uncertain) const Text('Resultado de OCR incierto. Consulta su estado antes de reenviar.'),
        Wrap(spacing: 12, runSpacing: 8, children: [
          OutlinedButton(onPressed: locked ? null : _refresh, child: const Text('Actualizar estado')),
          if (document?.state == 'publicado')
            OutlinedButton(onPressed: locked || _refreshRequired ? null : () => _request(_Action.withdraw),
                child: const Text('Retirar publicación')),
        ]),
        if (detail != null && detail.versions.isEmpty)
          const Text('El documento todavía no tiene una versión PDF.'),
        if (detail != null && detail.versions.isNotEmpty)
          DropdownButton<String>(
            value: version?.hash, isExpanded: true, hint: const Text('Seleccionar versión'),
            items: [for (final item in detail.versions) DropdownMenuItem(
              value: item.hash, child: Text('${item.hash.substring(0, 12)} · ${item.pageCount} páginas'),
            )],
            onChanged: locked || _unknownOcr || _refreshRequired ? null : (hash) {
              if (hash != null && hash != version?.hash) {
                _selectVersion(detail.versions.singleWhere((v) => v.hash == hash));
              }
            },
          ),
        if (version != null) ...[
          SelectableText('SHA-256 del PDF: ${version.hash}'),
          Text('OCR: ${adminOcrStates[_attempt?.state] ?? 'Sin iniciar'}'),
          if (_attempt != null) SelectableText('Intento: ${_attempt!.id}'),
          if (_attempt?.failure == 'cuota_ocr') const Text('Cuota de OCR alcanzada.'),
          if (_attempt == null || (_attempt?.canRetry ?? false))
            Align(alignment: Alignment.centerLeft, child: OutlinedButton(
              onPressed: locked || !_canStart ? null : () => _request(_Action.ocr),
              child: Text(_attempt == null && !_unknownOcr ? 'Iniciar OCR' : 'Reenviar OCR'),
            )),
          DropdownButton<int>(
            value: _page, isExpanded: true,
            onChanged: locked ? null : (value) => setState(() => _page = value!),
            items: [for (var i = 1; i <= version.pageCount; i++)
              DropdownMenuItem(value: i, child: Text('Página $i de ${version.pageCount}'))],
          ),
          LayoutBuilder(builder: (context, constraints) {
            if (constraints.maxWidth >= 870) {
              return Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Expanded(child: _pdfCard()), const SizedBox(width: 12),
                Expanded(child: _textCard(locked)),
              ]);
            }
            return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              Wrap(spacing: 8, children: [
                ChoiceChip(label: const Text('PDF'), selected: _showPdf,
                    onSelected: (_) => setState(() => _showPdf = true)),
                ChoiceChip(label: const Text('Texto OCR'), selected: !_showPdf,
                    onSelected: (_) => setState(() => _showPdf = false)),
              ]),
              if (_showPdf) _pdfCard() else _textCard(locked),
            ]);
          }),
          if (document?.documentDate == null)
            const Text('El documento requiere una fecha oficial para publicar.'),
          Text('${_approved.length} de ${version.pageCount} páginas seleccionadas'),
          Align(alignment: Alignment.centerLeft, child: FilledButton(
            onPressed: locked || !_canPublish ? null : () => _request(_Action.publish),
            child: const Text('Revisar publicación'),
          )),
        ],
        if (_action != null) _confirmation(),
      ],
    );
  }

  Widget _card(List<Widget> children, {Key? key}) => Card(
    key: key,
    child: Padding(padding: const EdgeInsets.all(16), child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch, children: children,
    )),
  );

  Widget _pdfCard() => _card([
    const Text('PDF original'),
    if (_pdfError != null) Text(_pdfError!),
    if (_pdf != null)
      AdminReviewPdf(key: ObjectKey(_pdf), bytes: _pdf!, page: _page)
    else if (_pdfError == null) const Text('Consultando PDF…'),
  ]);

  Widget _textCard(bool locked) {
    final page = _current;
    return _card([
      Text('Texto de la página $_page', style: Theme.of(context).textTheme.titleMedium),
      if (_pagesError != null) Text(_pagesError!),
      if (page == null && _pagesError == null)
        const Text('Todavía no hay texto de OCR para esta página.'),
      if (page != null) ...[
        const SizedBox(height: 12), const Text('OCR original'),
        SelectableText(page.original.isEmpty ? 'Sin texto extraído' : page.original),
        const SizedBox(height: 12), const Text('Corrección guardada'),
        SelectableText(page.correction ?? 'Sin corrección'),
        if (page.published) const Text('Incluida en la publicación registrada'),
        Align(alignment: Alignment.centerLeft, child: OutlinedButton(
          onPressed: locked || _refreshRequired ? null : () => _request(_Action.edit),
          child: const Text('Corregir texto'),
        )),
        CheckboxListTile(
          contentPadding: EdgeInsets.zero,
          title: const Text('Incluir esta página al publicar'),
          value: _approved.contains(page.number),
          onChanged: locked || _refreshRequired || page.text.trim().isEmpty ? null : (checked) {
            setState(() {
              if (checked == true) {
                _approved.add(page.number);
              } else {
                _approved.remove(page.number);
              }
            });
          },
        ),
      ],
    ]);
  }

  Widget _confirmation() {
    final action = _action!;
    final approved = _approved.toList()..sort();
    final excluded = [for (var i = 1; i <= (_version?.pageCount ?? 0); i++)
      if (!_approved.contains(i)) i];
    final title = switch (action) {
      _Action.edit => 'Corregir página $_page',
      _Action.ocr => 'Confirmar intento de OCR',
      _Action.publish => 'Confirmar publicación',
      _Action.withdraw => 'Confirmar retiro',
    };
    return _card([
      Text(title, style: Theme.of(context).textTheme.titleLarge),
      if (action == _Action.edit || action == _Action.withdraw)
        TextField(controller: _input, enabled: !_busy, minLines: 2, maxLines: 5,
          maxLength: action == _Action.withdraw ? 500 : null,
          decoration: InputDecoration(labelText: action == _Action.edit
            ? 'Texto corregido' : 'Motivo del retiro', errorText: _inputError)),
      if (action == _Action.ocr)
        Text(_uncertain ? 'El intento previo pudo procesarse. Confirma el reenvío de esta versión.'
          : 'Se enviará esta versión al servicio de OCR.'),
      if (action == _Action.publish) ...[
        Text('Páginas incluidas: ${approved.join(', ')}.'),
        if (excluded.isNotEmpty)
          Text('Publicación parcial. Páginas excluidas: ${excluded.join(', ')}.'),
        const Text('Las páginas incluidas aparecerán en el portal público.'),
        TextField(controller: _related, enabled: !_busy, decoration: InputDecoration(
          labelText: 'IDs de fichas relacionadas (opcional)', helperText: 'Sepáralos por comas.',
          errorText: _inputError,
        )),
      ],
      if (action == _Action.withdraw)
        const Text('La ficha dejará de aparecer en el portal público.'),
      const SizedBox(height: 12),
      Wrap(spacing: 8, runSpacing: 8, children: [
        TextButton(onPressed: _busy ? null : () => setState(() => _action = null),
            child: const Text('Cancelar')),
        FilledButton(onPressed: _busy ? null : _submit, child: Text(switch (action) {
          _Action.edit => 'Guardar corrección',
          _Action.ocr => 'Confirmar OCR',
          _Action.publish => 'Publicar ahora',
          _Action.withdraw => 'Retirar ahora',
        })),
      ]),
    ], key: _confirmationKey);
  }
}

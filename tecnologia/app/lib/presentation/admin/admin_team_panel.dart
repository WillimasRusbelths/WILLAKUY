import 'package:flutter/material.dart';
import '../../domain/admin_repository.dart';
import '../../domain/admin_team_repository.dart';
import 'admin_access_controller.dart';
import 'google_button.dart';

enum _Change { authorize, cancel, revoke }

class AdminTeamPanel extends StatefulWidget {
  const AdminTeamPanel({
    super.key,
    required this.access,
    required this.repository,
    required this.history,
    this.googleButton = googleIdentityButton,
  });

  final AdminAccessController access;
  final AdminTeamRepository repository;
  final bool history;
  final AdminGoogleButtonBuilder googleButton;

  @override
  State<AdminTeamPanel> createState() => _AdminTeamPanelState();
}

class _AdminTeamPanelState extends State<AdminTeamPanel> {
  final _input = TextEditingController();
  final _action = TextEditingController(), _actor = TextEditingController();
  final _resource = TextEditingController();
  final _form = GlobalKey<FormState>();
  final _filterForm = GlobalKey<FormState>();
  DateTime? _from, _until;
  AdminAuditFilter _filter = const AdminAuditFilter();
  AdminTeamPage<AdminAccount>? _accounts;
  AdminTeamPage<AdminAuditEvent>? _history;
  int _page = 1;
  bool _loading = true, _working = false, _reauthNeeded = false;
  bool _checkBeforeRetry = false;
  String? _listError, _message, _changeError;
  _Change? _change;
  AdminAccount? _target;
  AdminChallenge? _challenge;

  @override
  void initState() {
    super.initState();
    _load(1);
  }

  @override
  void dispose() {
    for (final controller in [_input, _action, _actor, _resource]) {
      controller.dispose();
    }
    super.dispose();
  }

  AdminSession? get _session => widget.access.state == AdminAccessState.authorized
      ? widget.access.session : null;

  String _error(AdminFailure e) => switch (e.codigo) {
    'ultimo_administrador' => 'Debe quedar al menos un administrador activo.',
    'duplicado_incompatible' => 'El correo ya tiene acceso o una autorización pendiente.',
    'no_disponible' => 'El acceso seleccionado ya no está disponible. Actualiza la lista.',
    'entrada_invalida' => 'Revisa los datos e inténtalo de nuevo.',
    'acceso_denegado' => 'Confirma con la misma cuenta de Google que inició la sesión.',
    'credencial_invalida' => 'La verificación de Google venció o no pudo confirmarse.',
    'limite_temporal' => 'Espera un momento y vuelve a intentarlo.',
    _ => 'No se pudo completar la solicitud. Inténtalo de nuevo.',
  };

  void _rejectIfNeeded(AdminFailure e, String actor) {
    if (_session?.id == actor &&
        (e.status == 401 || (e.status == 403 && e.codigo == 'acceso_denegado'))) {
      widget.access.rejectAccess(e);
    }
  }

  Future<void> _load(int page) async {
    final actor = _session?.id;
    if (actor == null) return;
    setState(() {
      _loading = true;
      _listError = null;
      _page = page;
      _accounts = null;
      _history = null;
    });
    try {
      if (widget.history) {
        final result = await widget.repository.listAdminAudit(page, _filter);
        if (!mounted || _session?.id != actor) return;
        setState(() => _history = result);
      } else {
        final result = await widget.repository.listAdminAccounts(page);
        if (!mounted || _session?.id != actor) return;
        if (page > 1 && result.items.isEmpty) {
          await _load(page - 1);
          return;
        }
        setState(() {
          _accounts = result;
          _checkBeforeRetry = false;
        });
      }
    } on AdminFailure catch (e) {
      _rejectIfNeeded(e, actor);
      if (mounted) setState(() => _listError = _error(e));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  void _begin(_Change change, [AdminAccount? target]) {
    if (_working || _session == null) return;
    _input.clear();
    setState(() {
      _change = change;
      _target = target;
      _message = null;
      _changeError = null;
      _challenge = null;
      _reauthNeeded = _session!.reautenticar;
    });
  }

  void _closeChange() {
    _input.clear();
    setState(() {
      _change = null;
      _target = null;
      _challenge = null;
      _changeError = null;
    });
  }

  Future<void> _startVerification() async {
    final actor = _session?.id;
    if (_working || actor == null) return;
    setState(() {
      _working = true;
      _changeError = null;
      _challenge = null;
    });
    try {
      final challenge = await widget.access.repository.emitirDesafio();
      if (mounted && _session?.id == actor) {
        setState(() => _challenge = challenge);
      }
    } on AdminFailure catch (e) {
      if (mounted) setState(() => _changeError = _error(e));
    } finally {
      if (mounted) setState(() => _working = false);
    }
  }

  Future<void> _verify(String credential) async {
    final challenge = _challenge;
    if (_working || challenge == null || _session == null) return;
    setState(() {
      _working = true;
      _challenge = null;
      _changeError = null;
    });
    try {
      final verified = await widget.access.reauthenticate(
        widget.repository, credential, challenge,
      );
      if (mounted && verified) setState(() => _reauthNeeded = false);
    } on AdminFailure catch (e) {
      if (mounted) setState(() => _changeError = _error(e));
    } finally {
      if (mounted) setState(() => _working = false);
    }
  }

  Future<void> _apply() async {
    final session = _session;
    final change = _change;
    if (session == null || change == null || _working ||
        _checkBeforeRetry || !_form.currentState!.validate()) {
      return;
    }
    if (_reauthNeeded || session.reautenticar) {
      setState(() => _reauthNeeded = true);
      await _startVerification();
      return;
    }
    final target = _target;
    final value = _input.text.trim();
    setState(() {
      _working = true;
      _changeError = null;
    });
    try {
      final String success;
      switch (change) {
        case _Change.authorize:
          await widget.repository.authorizeAdmin(value, session.csrf);
          success = 'Autorización registrada. La cuenta se vinculará al iniciar sesión con Google.';
        case _Change.cancel:
          await widget.repository.cancelAdminAuthorization(target!.id, session.csrf);
          success = 'Autorización cancelada.';
        case _Change.revoke:
          await widget.repository.revokeAdmin(target!.id, value, session.csrf);
          if (target.id == session.id) {
            _rejectIfNeeded(const AdminFailure('acceso_denegado', status: 403), session.id);
            return;
          }
          success = 'Acceso revocado.';
      }
      if (!mounted || _session?.id != session.id) return;
      _closeChange();
      setState(() => _message = success);
      await _load(_page);
    } on AdminFailure catch (e) {
      if (e.codigo != 'reautenticacion_requerida') _rejectIfNeeded(e, session.id);
      if (!mounted || _session?.id != session.id) return;
      if (e.codigo == 'reautenticacion_requerida') {
        setState(() {
          _reauthNeeded = true;
          _changeError = 'Vuelve a verificar tu cuenta con Google para continuar.';
        });
      } else if (e.status == null || e.status! >= 500) {
        _closeChange();
        setState(() {
          _checkBeforeRetry = true;
          _message = 'No se pudo confirmar el cambio. Actualiza la lista antes de volver a intentarlo.';
        });
      } else {
        setState(() => _changeError = _error(e));
      }
    } finally {
      if (mounted) setState(() => _working = false);
    }
  }

  String _date(DateTime value) {
    final date = value.toUtc().subtract(const Duration(hours: 5));
    return '${_calendarDate(date)} · ${_two(date.hour)}:${_two(date.minute)} (Lima)';
  }

  String _two(int value) => value.toString().padLeft(2, '0');
  String _calendarDate(DateTime date) => '${_two(date.day)}/${_two(date.month)}/${date.year}';

  Future<void> _pickDay(bool from) async {
    final chosen = await showDatePicker(
      context: context,
      initialDate: from ? _from : _until,
      firstDate: DateTime(2000),
      lastDate: DateTime(2100),
    );
    if (chosen == null || !mounted) return;
    setState(() {
      if (from) {
        _from = chosen;
      } else {
        _until = chosen;
      }
    });
  }

  void _applyFilters() {
    if (_loading || !_filterForm.currentState!.validate()) return;
    final from = _from, until = _until;
    if (from != null && until != null && from.isAfter(until)) {
      setState(() => _listError = 'La fecha Desde debe ser anterior o igual a Hasta.');
      return;
    }
    String? value(TextEditingController controller) =>
        controller.text.trim().isEmpty ? null : controller.text.trim();
    _filter = AdminAuditFilter(
      action: value(_action), actor: value(_actor), resource: value(_resource),
      from: from == null ? null : DateTime.utc(from.year, from.month, from.day, 5),
      until: until == null ? null : DateTime.utc(until.year, until.month, until.day + 1, 5)
          .subtract(const Duration(microseconds: 1)),
    );
    _load(1);
  }

  @override
  Widget build(BuildContext context) {
    if (_session == null) return const SizedBox.shrink();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Semantics(
          header: true,
          child: Text(widget.history ? 'Historial' : 'Administradores',
            style: Theme.of(context).textTheme.headlineSmall),
        ),
        const SizedBox(height: 16),
        if (widget.history)
          _filterFields()
        else if (_change != null)
          _confirmation()
        else
          Align(
            alignment: Alignment.centerLeft,
            child: FilledButton.icon(
              onPressed: _working || _loading || _checkBeforeRetry
                  ? null : () => _begin(_Change.authorize),
              icon: const Icon(Icons.person_add_alt_1),
              label: const Text('Autorizar administrador'),
            ),
          ),
        if (_message != null) _notice(_message!),
        if (_listError != null) _notice(_listError!),
        if (_loading) const LinearProgressIndicator(),
        if (_listError != null || _checkBeforeRetry)
          Align(
            alignment: Alignment.centerLeft,
            child: OutlinedButton(
              onPressed: _loading || _working ? null : () => _load(_page),
              child: const Text('Actualizar lista'),
            ),
          ),
        if (_accounts case final accounts?) _accountList(accounts),
        if (_history case final history?) _auditList(history),
      ],
    );
  }

  Widget _notice(String text) => Semantics(
    liveRegion: true,
    child: Padding(padding: const EdgeInsets.symmetric(vertical: 10), child: Text(text)),
  );

  Widget _confirmation() {
    final change = _change!;
    final email = change == _Change.authorize;
    final revoke = change == _Change.revoke;
    final needsGoogle = _reauthNeeded || _session!.reautenticar;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Form(
          key: _form,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(switch (change) {
                _Change.authorize => 'Confirmar autorización',
                _Change.cancel => 'Cancelar autorización pendiente',
                _Change.revoke => 'Confirmar revocación',
              }, style: Theme.of(context).textTheme.titleLarge),
              if (_target != null) Text(_target!.email),
              if (revoke)
                const Text('Se cerrarán todas las sesiones de esta cuenta.'),
              if (email || revoke)
                TextFormField(
                  controller: _input,
                  enabled: !_working && _challenge == null,
                  keyboardType: email ? TextInputType.emailAddress : TextInputType.multiline,
                  maxLength: email ? 254 : 500,
                  decoration: InputDecoration(
                    labelText: email ? 'Correo de Google' : 'Motivo de revocación',
                  ),
                  validator: (value) {
                    final input = value?.trim() ?? '';
                    if (email && !RegExp(r'^[^\s@]+@[^\s@]+\.[^\s@]+$').hasMatch(input)) {
                      return 'Ingresa un correo de Google válido.';
                    }
                    if (revoke && input.isEmpty) return 'Indica el motivo.';
                    return null;
                  },
                ),
              if (needsGoogle)
                const Text('Verifica tu identidad con la misma cuenta de Google.'),
              if (_changeError != null) _notice(_changeError!),
              if (_challenge case final challenge?)
                KeyedSubtree(
                  key: ValueKey(challenge.id),
                  child: widget.googleButton(
                    clientId: widget.access.clientId,
                    nonce: challenge.nonce,
                    onCredential: (credential) {
                      if (_challenge?.id == challenge.id) _verify(credential);
                    },
                    onError: () {
                      if (!mounted || _challenge?.id != challenge.id) return;
                      setState(() {
                        _challenge = null;
                        _changeError = 'Google no está disponible. Vuelve a intentarlo.';
                      });
                    },
                  ),
                ),
              if (_working) const LinearProgressIndicator(),
              Wrap(
                spacing: 8,
                children: [
                  TextButton(
                    onPressed: _working ? null : _closeChange,
                    child: const Text('Volver'),
                  ),
                  if (_challenge == null)
                    FilledButton(
                      onPressed: _working ? null : _apply,
                      child: Text(needsGoogle ? 'Verificar con Google' : 'Confirmar cambio'),
                    )
                  else
                    TextButton(
                      onPressed: _working ? null : _startVerification,
                      child: const Text('Renovar verificación'),
                    ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _accountList(AdminTeamPage<AdminAccount> page) {
    final knowsActiveCount = page.page == 1 &&
        (page.total == page.items.length || page.items.any((account) => !account.active));
    final onlyActive = knowsActiveCount && page.items.where((a) => a.active).length == 1;
    return Column(
      children: [
        if (page.items.isEmpty) const Text('No hay administradores ni autorizaciones pendientes.'),
        for (final account in page.items)
          Card(
            child: ListTile(
              title: Text(account.email),
              subtitle: Text(
                '${account.active ? 'Activo' : 'Pendiente de vincular'} · ${_date(account.since)}'
                '${account.active && onlyActive ? '\nÚltimo administrador activo' : ''}',
              ),
              trailing: IconButton(
                tooltip: account.active ? 'Revocar acceso' : 'Cancelar autorización',
                icon: Icon(account.active ? Icons.person_remove_outlined : Icons.cancel_outlined),
                onPressed: _working || _checkBeforeRetry || _change != null ||
                    (onlyActive && account.active)
                    ? null : () => _begin(account.active ? _Change.revoke : _Change.cancel, account),
              ),
            ),
          ),
        _pagination(page.page, page.hasNext),
      ],
    );
  }

  Widget _filterFields() => Form(
    key: _filterForm,
    child: Wrap(
      spacing: 12,
      runSpacing: 10,
      crossAxisAlignment: WrapCrossAlignment.center,
      children: [
        _filterField(_action, 'Acción', max: 80),
        _filterField(_resource, 'ID del recurso', pattern: RegExp(r'^[a-zA-Z0-9_-]{1,80}$')),
        _filterField(_actor, 'ID del administrador',
          pattern: RegExp(r'^[a-fA-F0-9]{8}(-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}$')),
        OutlinedButton(
          onPressed: _loading ? null : () => _pickDay(true),
          child: Text(_from == null ? 'Desde' : 'Desde ${_calendarDate(_from!)}'),
        ),
        OutlinedButton(
          onPressed: _loading ? null : () => _pickDay(false),
          child: Text(_until == null ? 'Hasta' : 'Hasta ${_calendarDate(_until!)}'),
        ),
        FilledButton(onPressed: _loading ? null : _applyFilters, child: const Text('Filtrar historial')),
        TextButton(
          onPressed: _loading ? null : () {
            _action.clear();
            _resource.clear();
            _actor.clear();
            _from = null;
            _until = null;
            _applyFilters();
          },
          child: const Text('Limpiar filtros'),
        ),
      ],
    ),
  );

  Widget _filterField(TextEditingController controller, String label,
    {int? max, RegExp? pattern}) => SizedBox(
    width: 230,
    child: TextFormField(
      controller: controller,
      decoration: InputDecoration(labelText: label),
      validator: (value) {
        final text = value?.trim() ?? '';
        return text.isNotEmpty &&
            ((max != null && text.length > max) || (pattern != null && !pattern.hasMatch(text)))
            ? 'Revisa el formato.' : null;
      },
    ),
  );

  Widget _auditList(AdminTeamPage<AdminAuditEvent> page) => Column(
    children: [
      if (page.items.isEmpty) const Text('No hay eventos con estos filtros.'),
      for (final event in page.items)
        Card(
          child: ListTile(
            title: Text(switch (event.action) {
              'admin_autorizado' => 'Administrador autorizado',
              'admin_revocado' => 'Administrador revocado',
              'admin_autorizacion_cancelada' => 'Autorización cancelada',
              _ => event.action,
            }),
            subtitle: Text(
              '${_date(event.at)} · ${event.result}\n'
              'Administrador: ${event.actor}\nRecurso: ${event.resource}'
              '${event.reason == null ? '' : '\nMotivo: ${event.reason}'}',
            ),
          ),
        ),
      _pagination(page.page, page.hasNext),
    ],
  );

  Widget _pagination(int page, bool hasNext) => Wrap(
    alignment: WrapAlignment.center,
    crossAxisAlignment: WrapCrossAlignment.center,
    spacing: 8,
    children: [
      TextButton(
        onPressed: page > 1 && !_loading && !_working && _change == null
            ? () => _load(page - 1) : null,
        child: const Text('Anterior'),
      ),
      Text('Página $page'),
      TextButton(
        onPressed: hasNext && !_loading && !_working && _change == null
            ? () => _load(page + 1) : null,
        child: const Text('Siguiente'),
      ),
    ],
  );
}

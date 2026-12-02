import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../theme.dart';
import '../widgets/brand.dart';
import 'admin_access_controller.dart';
import 'google_button.dart';
import '../../domain/admin_documents_repository.dart';
import 'admin_documents_panel.dart';

typedef AdminGoogleButtonBuilder =
    Widget Function({
      required String clientId,
      required String nonce,
      required ValueChanged<String> onCredential,
      required VoidCallback onError,
    });

Future<bool> mostrarAccesoAdministrativo(
  BuildContext context,
  AdminAccessController controller, {
  AdminGoogleButtonBuilder? googleButton,
}) async {
  final result = await showDialog<bool>(
    context: context,
    barrierDismissible: false,
    builder: (_) => Dialog(
      backgroundColor: Colors.white,
      insetPadding: const EdgeInsets.all(20),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 440),
        child: AdminAccessView(
          controller: controller,
          googleButton: googleButton,
          onClose: () => Navigator.of(context, rootNavigator: true).pop(false),
          onAuthorized: () =>
              Navigator.of(context, rootNavigator: true).pop(true),
        ),
      ),
    ),
  );
  controller.cancelAttempt();
  return result ?? false;
}

class AdminAccessView extends StatefulWidget {
  const AdminAccessView({
    super.key,
    required this.controller,
    required this.onClose,
    required this.onAuthorized,
    this.googleButton,
    this.initialize = true,
  });
  final bool initialize;
  final AdminAccessController controller;
  final VoidCallback onClose, onAuthorized;
  final AdminGoogleButtonBuilder? googleButton;
  @override
  State<AdminAccessView> createState() => _AdminAccessViewState();
}

class _AdminAccessViewState extends State<AdminAccessView> {
  bool _delivered = false;
  @override
  void initState() {
    super.initState();
    widget.controller.addListener(_listen);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted && widget.initialize) widget.controller.prepare();
    });
  }

  void _listen() {
    if (!mounted) return;
    if (widget.controller.state == AdminAccessState.authorized && !_delivered) {
      _delivered = true;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) widget.onAuthorized();
      });
    }
  }

  @override
  void dispose() {
    widget.controller.removeListener(_listen);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: widget.controller,
    builder: (context, _) {
      final c = widget.controller;
      final busy = {
        AdminAccessState.checking,
        AdminAccessState.authenticating,
      }.contains(c.state);
      return CallbackShortcuts(
        bindings: {
          const SingleActivator(LogicalKeyboardKey.escape): widget.onClose,
        },
        child: Focus(
          autofocus: true,
          child: SingleChildScrollView(
            child: Padding(
              padding: const EdgeInsets.all(28),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Align(
                    alignment: Alignment.centerRight,
                    child: IconButton(
                      tooltip: 'Cerrar acceso administrativo',
                      onPressed: widget.onClose,
                      icon: const Icon(Icons.close),
                    ),
                  ),
                  const FittedBox(
                    fit: BoxFit.scaleDown,
                    child: WillakuyBrand(compact: true),
                  ),
                  const SizedBox(height: 28),
                  Semantics(
                    header: true,
                    child: const Text(
                      'Acceso administrativo',
                      textAlign: TextAlign.center,
                      style: TextStyle(
                        fontSize: 25,
                        fontWeight: FontWeight.w700,
                        color: WillakuyColors.navy,
                      ),
                    ),
                  ),
                  const SizedBox(height: 12),
                  const Text(
                    'Solo para personal autorizado de la DREA.',
                    textAlign: TextAlign.center,
                    style: TextStyle(color: WillakuyColors.muted, height: 1.5),
                  ),
                  const SizedBox(height: 28),
                  if (busy) ...[
                    const SizedBox(
                      width: 26,
                      height: 26,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    ),
                    const SizedBox(height: 16),
                    Text(
                      c.state == AdminAccessState.authenticating
                          ? 'Verificando tu acceso…'
                          : 'Comprobando tu sesión…',
                    ),
                  ] else if (c.state == AdminAccessState.ready &&
                      c.challenge != null) ...[
                    (widget.googleButton ?? googleIdentityButton)(
                      clientId: c.clientId,
                      nonce: c.challenge!.nonce,
                      onCredential: c.signIn,
                      onError: c.googleUnavailable,
                    ),
                    const SizedBox(height: 16),
                    const Text(
                      'Google verificará tu identidad.',
                      textAlign: TextAlign.center,
                      style: TextStyle(
                        fontSize: 13,
                        color: WillakuyColors.muted,
                      ),
                    ),
                    TextButton(
                      onPressed: () => c.prepare(renew: true),
                      child: const Text('Renovar acceso'),
                    ),
                  ] else if (c.state == AdminAccessState.notConfigured)
                    const Text(
                      'El acceso del personal aún no está configurado. Contacta con el responsable de WILLAKUY.',
                      textAlign: TextAlign.center,
                    )
                  else if (c.state != AdminAccessState.authorized) ...[
                    Icon(
                      c.state == AdminAccessState.denied
                          ? Icons.lock_outline
                          : Icons.info_outline,
                      color: WillakuyColors.steel,
                      size: 32,
                    ),
                    const SizedBox(height: 12),
                    Semantics(
                      liveRegion: true,
                      child: Text(
                        c.message ?? 'No pudimos verificar tu acceso.',
                        textAlign: TextAlign.center,
                        style: const TextStyle(height: 1.5),
                      ),
                    ),
                    const SizedBox(height: 16),
                    OutlinedButton(
                      onPressed: () => c.prepare(renew: true),
                      child: Text(
                        c.state == AdminAccessState.denied
                            ? 'Usar otra cuenta'
                            : 'Volver a intentarlo',
                      ),
                    ),
                  ],
                  const SizedBox(height: 24),
                  const Divider(),
                  TextButton(
                    onPressed: widget.onClose,
                    child: const Text('Volver al portal'),
                  ),
                ],
              ),
            ),
          ),
        ),
      );
    },
  );
}

/// Punto de entrada de ADM-11. La gestión documental se incorpora en ADM-12.
class AdminEntryPage extends StatefulWidget {
  const AdminEntryPage({
    super.key,
    required this.controller,
    this.googleButton,
  });
  final AdminAccessController controller;
  final AdminGoogleButtonBuilder? googleButton;
  @override
  State<AdminEntryPage> createState() => _AdminEntryPageState();
}

class _AdminEntryPageState extends State<AdminEntryPage>
    with WidgetsBindingObserver {
  bool _login = true;
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _login = widget.controller.state != AdminAccessState.authorized;
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed &&
        !_login &&
        widget.controller.state == AdminAccessState.authorized) {
      widget.controller.refreshSession();
    }
  }

  void _portal() {
    Navigator.of(context).popUntil((route) => route.isFirst);
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    if (_login) widget.controller.cancelAttempt();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: widget.controller,
    builder: (context, _) {
      final c = widget.controller;
      final active =
          c.state == AdminAccessState.authorized && c.session != null;
      if (active) _login = false;
      final repository = c.repository;
      if (active && repository is AdminDocumentsRepository) {
        return AdminDocumentsPanel(
          key: ValueKey(c.session!.id),
          access: c,
          repository: repository as AdminDocumentsRepository,
          onPortal: _portal,
        );
      }
      return Scaffold(
        backgroundColor: WillakuyColors.pale,
        appBar: AppBar(
          title: const Text('Administración'),
          actions: [
            TextButton(
              onPressed: _portal,
              child: const Text('Ver portal público'),
            ),
          ],
        ),
        body: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 520),
              child: Card(
                color: Colors.white,
                margin: const EdgeInsets.all(20),
                child: active
                    ? Padding(
                        padding: const EdgeInsets.all(32),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            const FittedBox(
                              fit: BoxFit.scaleDown,
                              child: WillakuyBrand(compact: true),
                            ),
                            const SizedBox(height: 24),
                            const Icon(
                              Icons.verified_user_outlined,
                              size: 40,
                              color: WillakuyColors.steel,
                            ),
                            const SizedBox(height: 16),
                            Semantics(
                              container: true,
                              header: true,
                              child: const Text(
                                'Sesión administrativa activa',
                                textAlign: TextAlign.center,
                                style: TextStyle(
                                  fontSize: 23,
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                            ),
                            const SizedBox(height: 12),
                            Semantics(
                              container: true,
                              child: Text(
                                c.session!.correo,
                                textAlign: TextAlign.center,
                              ),
                            ),
                            const SizedBox(height: 12),
                            const Text('Tu acceso está habilitado.'),
                            if (c.message != null)
                              Padding(
                                padding: const EdgeInsets.only(top: 16),
                                child: Semantics(
                                  container: true,
                                  liveRegion: true,
                                  child: Text(
                                    c.message!,
                                    textAlign: TextAlign.center,
                                  ),
                                ),
                              ),
                            const SizedBox(height: 24),
                            OutlinedButton.icon(
                              onPressed: c.closing
                                  ? null
                                  : () async {
                                      if (await c.logout() && mounted) {
                                        _portal();
                                      }
                                    },
                              icon: const Icon(Icons.logout),
                              label: Text(
                                c.closing
                                    ? 'Cerrando sesión…'
                                    : 'Cerrar sesión',
                              ),
                            ),
                          ],
                        ),
                      )
                    : AdminAccessView(
                        key: ValueKey(_login),
                        initialize: _login,
                        controller: c,
                        googleButton: widget.googleButton,
                        onClose: _portal,
                        onAuthorized: () {
                          if (mounted) setState(() => _login = false);
                        },
                      ),
              ),
            ),
          ),
        ),
      );
    },
  );
}

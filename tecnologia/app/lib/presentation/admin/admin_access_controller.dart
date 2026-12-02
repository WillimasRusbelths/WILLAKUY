import 'dart:async';
import 'package:flutter/foundation.dart';
import '../../domain/admin_repository.dart';
import '../../domain/admin_team_repository.dart';

enum AdminAccessState {
  checking,
  ready,
  authenticating,
  authorized,
  denied,
  expired,
  unavailable,
  notConfigured,
}

class AdminAccessController extends ChangeNotifier {
  AdminAccessController(this.repository, {required this.clientId});
  final AdminRepository repository;
  final String clientId;
  AdminAccessState state = AdminAccessState.checking;
  AdminSession? session;
  AdminChallenge? challenge;
  String? message;
  bool closing = false;
  bool _refreshing = false;
  bool reauthenticating = false;
  int _generation = 0;
  bool _disposed = false;
  Timer? _expiry;

  bool _current(int generation) => !_disposed && _generation == generation;
  void _emit() {
    if (!_disposed) notifyListeners();
  }

  bool get configured => RegExp(
    r'^[a-zA-Z0-9_-]+\.apps\.googleusercontent\.com$',
  ).hasMatch(clientId);

  void _authorized(AdminSession value) {
    if (!value.vence.isAfter(DateTime.now().toUtc())) {
      throw const AdminFailure('sesion_vencida', status: 401);
    }
    session = value;
    challenge = null;
    state = AdminAccessState.authorized;
    _expiry?.cancel();
    _expiry = Timer(value.vence.difference(DateTime.now().toUtc()), () {
      cancelAttempt();
      session = null;
      state = AdminAccessState.expired;
      message = 'Tu sesión ha vencido. Vuelve a iniciar sesión.';
      _emit();
    });
  }

  Future<void> prepare({bool renew = false}) async {
    final g = ++_generation;
    _expiry?.cancel();
    session = null;
    challenge = null;
    message = null;
    state = AdminAccessState.checking;
    if (!configured) {
      state = AdminAccessState.notConfigured;
      _emit();
      return;
    }
    _emit();
    try {
      try {
        final value = await repository.consultarSesion();
        if (!_current(g)) return;
        _authorized(value);
        _emit();
        return;
      } on AdminFailure catch (e) {
        if (e.status != 401) rethrow;
        if (e.codigo == 'sesion_vencida' && !renew) {
          if (_current(g)) _failed(e);
          return;
        }
      }
      if (!_current(g)) return;
      if (!configured) {
        state = AdminAccessState.notConfigured;
        _emit();
        return;
      }
      final value = await repository.emitirDesafio();
      if (!_current(g)) return;
      if (!value.vence.isAfter(DateTime.now().toUtc())) {
        throw const AdminFailure('credencial_invalida');
      }
      challenge = value;
      state = AdminAccessState.ready;
      _emit();
    } catch (e) {
      if (_current(g)) _failed(e);
    }
  }

  Future<void> signIn(String credential) async {
    if (state != AdminAccessState.ready || challenge == null) return;
    final d = challenge!;
    if (!d.vence.isAfter(DateTime.now().toUtc())) {
      _failed(const AdminFailure('credencial_invalida'));
      return;
    }
    final g = ++_generation;
    challenge = null;
    message = null;
    state = AdminAccessState.authenticating;
    _emit();
    try {
      final value = await repository.ingresar(credential, d);
      if (!_current(g)) return;
      _authorized(value);
      _emit();
    } catch (e) {
      if (_current(g)) _failed(e);
    }
  }

  void googleUnavailable() {
    if (state == AdminAccessState.ready) {
      _failed(const AdminFailure('google_no_disponible'));
    }
  }

  void _failed(Object error) {
    session = null;
    challenge = null;
    final failure = error is AdminFailure
        ? error
        : const AdminFailure('servicio_no_disponible');
    if (failure.status == 403 && failure.codigo == 'acceso_denegado') {
      state = AdminAccessState.denied;
      message =
          'Tu cuenta no tiene acceso administrativo. Solicita autorización al encargado.';
    } else if (failure.codigo == 'sesion_vencida') {
      state = AdminAccessState.expired;
      message = 'Tu sesión ha vencido. Vuelve a iniciar sesión.';
    } else {
      state = AdminAccessState.unavailable;
      message = failure.status == 401 || failure.codigo == 'credencial_invalida'
          ? 'No pudimos verificar tu acceso. Vuelve a intentarlo con Google.'
          : failure.status == 429
          ? 'Hay varios accesos en curso. Espera un momento y vuelve a intentarlo.'
          : 'No pudimos conectar con el acceso del personal. Inténtalo de nuevo.';
    }
    _emit();
  }

  Future<bool> reauthenticate(
    AdminTeamRepository team,
    String credential,
    AdminChallenge challenge,
  ) async {
    final current = session;
    if (current == null || !configured || closing || reauthenticating ||
        state != AdminAccessState.authorized) {
      return false;
    }
    if (!challenge.vence.isAfter(DateTime.now().toUtc())) {
      throw const AdminFailure('credencial_invalida');
    }

    final generation = ++_generation;
    reauthenticating = true;
    _emit();
    try {
      final value = await team.reauthenticate(credential, challenge);
      if (!_current(generation)) return false;
      if (value.id != current.id || value.reautenticar) {
        throw const AdminFailure('respuesta_invalida');
      }
      _authorized(value);
      message = null;
      return true;
    } on AdminFailure catch (error) {
      if (_current(generation) &&
          (error.codigo == 'sesion_requerida' ||
           error.codigo == 'sesion_vencida' ||
           error.codigo == 'sesion_revocada')) {
        rejectAccess(error);
      }
      rethrow;
    } finally {
      reauthenticating = false;
      _emit();
    }
  }

  Future<bool> logout() async {
    if (closing || reauthenticating || session == null) return false;
    final g = _generation;
    closing = true;
    message = null;
    _emit();
    try {
      await repository.cerrarSesion(session!.csrf);
      if (!_current(g)) return false;
      _expiry?.cancel();
      session = null;
      challenge = null;
      state = AdminAccessState.expired;
      message = 'Has cerrado tu sesión.';
      return true;
    } catch (_) {
      if (_current(g)) {
        message =
            'No pudimos confirmar el cierre de sesión. Inténtalo de nuevo.';
      }
      return false;
    } finally {
      closing = false;
      _emit();
    }
  }

  /// Revalidar al volver del selector de archivos sin desmontar el formulario.
  Future<void> refreshSession() async {
    if (_refreshing ||
        reauthenticating ||
        closing ||
        session == null ||
        state != AdminAccessState.authorized) {
      return;
    }
    _refreshing = true;
    final g = _generation;
    try {
      final value = await repository.consultarSesion();
      if (_current(g) && !closing) {
        _authorized(value);
        message = null;
        _emit();
      }
    } catch (e) {
      if (_current(g) && !closing) {
        if (e is AdminFailure && {401, 403}.contains(e.status)) {
          rejectAccess(e);
        } else {
          message =
              'No pudimos comprobar la sesión al volver. Comprueba tu conexión.';
          _emit();
        }
      }
    } finally {
      _refreshing = false;
    }
  }

  /// Una ruta privada también puede detectar revocación o vencimiento.
  void rejectAccess(AdminFailure failure) {
    _expiry?.cancel();
    cancelAttempt();
    _failed(
      failure.status == 401
          ? const AdminFailure('sesion_vencida', status: 401)
          : failure,
    );
  }

  void cancelAttempt() {
    _generation++;
    challenge = null;
  }

  @override
  void dispose() {
    _disposed = true;
    _generation++;
    _expiry?.cancel();
    super.dispose();
  }
}

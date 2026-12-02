import 'admin_repository.dart';

class AdminAccount {
  const AdminAccount({
    required this.id,
    required this.email,
    required this.active,
    required this.since,
  });

  final String id, email;
  final bool active;
  final DateTime since;
}

class AdminAuditEvent {
  const AdminAuditEvent({
    required this.id,
    required this.actor,
    required this.action,
    required this.resource,
    required this.at,
    required this.result,
    required this.reason,
  });

  final String id, actor, action, resource, result;
  final DateTime at;
  final String? reason;
}

class AdminTeamPage<T> {
  const AdminTeamPage(this.page, this.size, this.total, this.items);

  final int page, size, total;
  final List<T> items;
  bool get hasNext => page * size < total;
}

class AdminAuditFilter {
  const AdminAuditFilter({this.action, this.resource, this.actor, this.from, this.until});

  final String? action, resource, actor;
  final DateTime? from, until;

  Map<String, String> get query => {
    if (action != null) 'accion': action!,
    if (resource != null) 'recurso_id': resource!,
    if (actor != null) 'actor_id': actor!,
    if (from != null) 'desde': from!.toUtc().toIso8601String(),
    if (until != null) 'hasta': until!.toUtc().toIso8601String(),
  };
}

abstract interface class AdminTeamRepository {
  Future<AdminSession> reauthenticate(String credential, AdminChallenge challenge);
  Future<AdminTeamPage<AdminAccount>> listAdminAccounts(int page);
  Future<AdminTeamPage<AdminAuditEvent>> listAdminAudit(int page, AdminAuditFilter filter);
  Future<void> authorizeAdmin(String email, String csrf);
  Future<void> cancelAdminAuthorization(String id, String csrf);
  Future<void> revokeAdmin(String id, String reason, String csrf);
}

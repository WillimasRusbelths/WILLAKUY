class AdminFailure implements Exception {
  const AdminFailure(this.codigo, {this.status, this.solicitud, this.intentoId});
  final String codigo;
  final int? status;
  final String? solicitud, intentoId;
}

class AdminChallenge {
  const AdminChallenge({
    required this.id,
    required this.nonce,
    required this.csrf,
    required this.vence,
  });
  final String id;
  final String nonce;
  final String csrf;
  final DateTime vence;
}

class AdminSession {
  const AdminSession({
    required this.id,
    required this.correo,
    required this.csrf,
    required this.vence,
    required this.reautenticar,
  });
  final String id;
  final String correo;
  final String csrf;
  final DateTime vence;
  final bool reautenticar;
}

abstract interface class AdminRepository {
  Future<AdminSession> consultarSesion();
  Future<AdminChallenge> emitirDesafio();
  Future<AdminSession> ingresar(String credential, AdminChallenge desafio);
  Future<void> cerrarSesion(String csrf);
}

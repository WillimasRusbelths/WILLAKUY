import 'package:flutter/services.dart';

abstract interface class CredencialStore {
  Future<String?> leer();
  Future<void> guardar(String valor);
  Future<void> borrar();
}

/// Clave AES del AndroidKeyStore. El origen separa los servidores del piloto.
class AndroidCredencialStore implements CredencialStore {
  AndroidCredencialStore(this.origen);
  final String origen;
  static const canal = MethodChannel('pe.willakuy.piloto/instalacion');
  @override
  Future<String?> leer() =>
      canal.invokeMethod<String>('leer', {'origen': origen});
  @override
  Future<void> guardar(String valor) => canal.invokeMethod<void>('guardar', {
    'origen': origen,
    'credencial': valor,
  });
  @override
  Future<void> borrar() =>
      canal.invokeMethod<void>('borrar', {'origen': origen});
}

import 'catalogo_repository.dart';

enum AlcanceSeguimiento {
  documento('Este documento'),
  convocatoria('Esta convocatoria y sus publicaciones');

  const AlcanceSeguimiento(this.etiqueta);
  final String etiqueta;
}

class Seguimiento {
  const Seguimiento({
    required this.alcance,
    required this.publicacion,
    required this.creadoEn,
  });
  final AlcanceSeguimiento alcance;
  final Publicacion publicacion;
  final DateTime creadoEn;
}

class Aviso {
  const Aviso({
    required this.id,
    required this.motivo,
    required this.publicacion,
    required this.version,
    required this.creadoEn,
    this.leidoEn,
    this.relacionadaCon,
  });
  final int id;
  final String motivo, version;
  final String? relacionadaCon;
  final Publicacion publicacion;
  final DateTime creadoEn;
  final DateTime? leidoEn;
  bool get pendiente => leidoEn == null;
  String get etiqueta =>
      motivo == 'nueva_version' ? 'Nueva versión' : 'Publicación relacionada';
}

class PaginaAvisos {
  const PaginaAvisos({
    required this.items,
    required this.pagina,
    required this.total,
    required this.pendientes,
  });
  final List<Aviso> items;
  final int pagina, total, pendientes;
  bool get tieneSiguiente => pagina * 20 < total;
}

abstract interface class SeguimientosRepository {
  Future<List<Seguimiento>> listar();
  Future<Seguimiento> seguir(String id, AlcanceSeguimiento alcance);
  Future<void> dejarDeSeguir(String id, AlcanceSeguimiento alcance);
  Future<PaginaAvisos> avisos(int pagina);
  Future<Aviso> leer(int id);
}

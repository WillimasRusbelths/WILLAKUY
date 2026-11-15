import 'respuesta_documental.dart';

class Plaza {
  const Plaza({
    required this.id,
    required this.codigo,
    required this.institucion,
    required this.ugel,
    required this.cargo,
    required this.fechaPublicacion,
    required this.fechaCierre,
    required this.estado,
    required this.fuente,
  });

  final String id;
  final String codigo;
  final String institucion;
  final String ugel;
  final String cargo;
  final String fechaPublicacion;
  final String fechaCierre;
  final String estado;
  final Uri fuente;
}

class PaginaPlazas {
  const PaginaPlazas({
    required this.total,
    required this.pagina,
    required this.tamano,
    required this.plazas,
  });

  final int total;
  final int pagina;
  final int tamano;
  final List<Plaza> plazas;
  bool get tieneSiguiente => pagina * tamano < total;
}

class Fragmento {
  const Fragmento({
    required this.documentoId,
    required this.titulo,
    required this.version,
    required this.pagina,
    required this.texto,
    required this.fuente,
    required this.puntuacion,
  });

  final String documentoId;
  final String titulo;
  final String version;
  final int pagina;
  final String texto;
  final Uri fuente;
  final double puntuacion;
}

class ConsultaFailure implements Exception {
  const ConsultaFailure(this.mensaje);
  final String mensaje;
  @override
  String toString() => mensaje;
}

enum CodigoFalloRespuesta {
  entradaInvalida,
  generacionOcupada,
  generacionNoDisponible,
  generacionAgotada,
}

class RespuestaFailure extends ConsultaFailure {
  const RespuestaFailure(
    super.mensaje, {
    required this.codigo,
    required this.idSolicitud,
    required this.fuentes,
  });

  final CodigoFalloRespuesta codigo;
  final String idSolicitud;
  final Map<String, FuenteRespuesta> fuentes;
}

abstract interface class ConsultaRepository {
  Future<List<String>> catalogos();
  Future<PaginaPlazas> plazas({String? ugel, int pagina = 1});
  Future<Plaza> detalle(String id);
  Future<List<Fragmento>> buscar(String consulta, {int limite = 5});
  Future<RespuestaDocumental> responder(String consulta);
}

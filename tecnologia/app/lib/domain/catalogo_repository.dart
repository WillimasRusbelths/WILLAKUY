import 'consulta_repository.dart';

/// Modelos de presentación; el contrato HTTP de 2.1 sigue pendiente.
class Publicacion {
  const Publicacion({
    required this.id,
    required this.titulo,
    required this.tipo,
    required this.fecha,
    required this.fuente,
    required this.version,
    this.ugel,
    this.relacionadas = const [],
  });
  final String id, titulo, tipo, fecha, version;
  final Uri fuente;
  final String? ugel;
  final List<Publicacion> relacionadas;
}

class FiltroCatalogo {
  const FiltroCatalogo({
    this.texto = '',
    this.tipo,
    this.anio,
    this.ugel,
    this.pagina = 1,
  });
  final String texto;
  final String? tipo, ugel;
  final int? anio;
  final int pagina;
  FiltroCatalogo enPagina(int value) => FiltroCatalogo(
    texto: texto,
    tipo: tipo,
    anio: anio,
    ugel: ugel,
    pagina: value,
  );
}

class PaginaPublicaciones {
  const PaginaPublicaciones({
    required this.items,
    required this.pagina,
    required this.total,
    required this.tamano,
  });
  final List<Publicacion> items;
  final int pagina, total, tamano;
  bool get tieneSiguiente => pagina * tamano < total;
}

class OpcionesCatalogo {
  const OpcionesCatalogo({
    required this.tipos,
    required this.anios,
    required this.ugels,
  });
  final List<String> tipos, ugels;
  final List<int> anios;
}

/// Puerto para conectar 2.1 sin asumir sus URLs, JSON ni equivalencia de IDs.
abstract interface class CatalogoRepository {
  Future<OpcionesCatalogo> opciones();
  Future<PaginaPublicaciones> listar(FiltroCatalogo filtro);
  Future<Publicacion> detalle(String publicacionId);
  Future<Publicacion> desdeDocumento(String documentoId, String version);
}

class CatalogoPendiente implements CatalogoRepository {
  const CatalogoPendiente();
  Never _fallo() => throw const ConsultaFailure(
    'El catálogo está en preparación. Puedes continuar consultando documentos y plazas.',
  );
  @override
  Future<OpcionesCatalogo> opciones() async => _fallo();
  @override
  Future<PaginaPublicaciones> listar(FiltroCatalogo filtro) async => _fallo();
  @override
  Future<Publicacion> detalle(String publicacionId) async => _fallo();
  @override
  Future<Publicacion> desdeDocumento(
    String documentoId,
    String version,
  ) async => _fallo();
}

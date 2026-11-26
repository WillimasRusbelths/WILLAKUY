// Datos y transporte exclusivos de pruebas: no se importan desde lib/.
import 'package:willakuy_app/domain/catalogo_repository.dart';

Publicacion publicacionPrueba(
  String id, {
  List<Publicacion> relacionadas = const [],
}) => Publicacion(
  id: id,
  titulo: id == 'correccion' ? 'Fe de erratas DEMO-002' : 'Cronograma DEMO-001',
  tipo: id == 'correccion' ? 'Corrección' : 'Cronograma',
  fecha: '2027-01-04',
  fuente: Uri.parse('https://example.org/fixtures/$id.pdf'),
  version: 'b' * 64,
  ugel: 'UGEL-DEMO-A',
  relacionadas: relacionadas,
);

class CatalogoPrueba implements CatalogoRepository {
  final filtros = <FiltroCatalogo>[];
  final ids = <String>[];
  final documentos = <(String, String)>[];
  Future<PaginaPublicaciones> Function(FiltroCatalogo)? onListar;
  Future<Publicacion> Function(String)? onDetalle;
  @override
  Future<OpcionesCatalogo> opciones() async => const OpcionesCatalogo(
    tipos: ['Cronograma', 'Resolución'],
    anios: [2027, 2026],
    ugels: ['UGEL-DEMO-A', 'UGEL-DEMO-B'],
  );
  @override
  Future<PaginaPublicaciones> listar(FiltroCatalogo filtro) async {
    filtros.add(filtro);
    if (onListar != null) return onListar!(filtro);
    return PaginaPublicaciones(
      items: [publicacionPrueba('cronograma')],
      pagina: filtro.pagina,
      total: 2,
      tamano: 1,
    );
  }

  @override
  Future<Publicacion> detalle(String id) async {
    ids.add(id);
    return onDetalle != null
        ? onDetalle!(id)
        : publicacionPrueba(
            id,
            relacionadas: id == 'cronograma'
                ? [publicacionPrueba('correccion')]
                : [],
          );
  }

  @override
  Future<Publicacion> desdeDocumento(String documentoId, String version) async {
    documentos.add((documentoId, version));
    return detalle('cronograma');
  }
}

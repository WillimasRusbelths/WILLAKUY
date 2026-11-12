import 'consulta_repository.dart';

abstract interface class AsistentePlazasRepository {
  Future<RespuestaAsistentePlazas> consultarPlazas(String consulta);
}

sealed class RespuestaAsistentePlazas {
  const RespuestaAsistentePlazas();
}

final class AsistenteListado extends RespuestaAsistentePlazas {
  const AsistenteListado(this.pagina);

  final PaginaPlazas pagina;
}

final class AsistenteDetalle extends RespuestaAsistentePlazas {
  const AsistenteDetalle(this.plaza);

  final Plaza plaza;
}

final class AsistenteCatalogos extends RespuestaAsistentePlazas {
  const AsistenteCatalogos(this.ugels);

  final List<String> ugels;
}

final class AsistenteNoSoportada extends RespuestaAsistentePlazas {
  const AsistenteNoSoportada();
}

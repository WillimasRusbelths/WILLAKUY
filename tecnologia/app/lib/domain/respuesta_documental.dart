// Espacios reconocidos por str.strip() en el contrato HTTP J1.
final _bordesConsulta = RegExp(
  r'^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+|'
  r'[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+$',
);

String normalizarConsultaRespuesta(String consulta) =>
    consulta.replaceAll(_bordesConsulta, '');

enum EstadoRespuestaDocumental { respondida, sinEvidencia }

class FuenteRespuesta {
  const FuenteRespuesta({
    required this.citaId,
    required this.documentoId,
    required this.titulo,
    required this.version,
    required this.pagina,
    required this.texto,
    required this.fuente,
  });

  final String citaId;
  final String documentoId;
  final String titulo;
  final String version;
  final int pagina;
  final String texto;
  final Uri fuente;
}

class AfirmacionDocumental {
  const AfirmacionDocumental({required this.texto, required this.citas});

  final String texto;
  final List<String> citas;
}

class RespuestaDocumental {
  const RespuestaDocumental({
    required this.consulta,
    required this.estado,
    required this.afirmaciones,
    required this.fuentes,
  });

  final String consulta;
  final EstadoRespuestaDocumental estado;
  final List<AfirmacionDocumental> afirmaciones;
  final Map<String, FuenteRespuesta> fuentes;
}

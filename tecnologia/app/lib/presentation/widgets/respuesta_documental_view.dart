import 'package:flutter/material.dart';

import '../../domain/respuesta_documental.dart';
import 'async_result.dart';
import 'pasaje_documental.dart';

class RespuestaDocumentalView extends StatelessWidget {
  const RespuestaDocumentalView({super.key, required this.respuesta});

  final RespuestaDocumental respuesta;

  @override
  Widget build(BuildContext context) {
    if (respuesta.estado == EstadoRespuestaDocumental.sinEvidencia) {
      return const EmptyResult(
        message: 'No hay evidencia suficiente para responder esta consulta.',
      );
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const Text(
          'Respuesta documental. Abre las citas para revisar su respaldo.',
        ),
        const SizedBox(height: 12),
        for (final afirmacion in respuesta.afirmaciones)
          Card(
            margin: const EdgeInsets.only(bottom: 16),
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  SelectableText(afirmacion.texto),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 8,
                    children: [
                      for (final id in afirmacion.citas)
                        _Cita(fuente: respuesta.fuentes[id]!),
                    ],
                  ),
                ],
              ),
            ),
          ),
      ],
    );
  }
}

class EvidenciaDisponible extends StatelessWidget {
  const EvidenciaDisponible({super.key, required this.fuentes});

  final Iterable<FuenteRespuesta> fuentes;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      const Text('Evidencia recuperada'),
      const SizedBox(height: 8),
      Wrap(
        spacing: 8,
        children: [for (final fuente in fuentes) _Cita(fuente: fuente)],
      ),
    ],
  );
}

class _Cita extends StatelessWidget {
  const _Cita({required this.fuente});

  final FuenteRespuesta fuente;

  @override
  Widget build(BuildContext context) => OutlinedButton(
    onPressed: () => showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        scrollable: true,
        title: Text('Cita ${fuente.citaId}'),
        content: PasajeDocumental(
          titulo: fuente.titulo,
          pagina: fuente.pagina,
          texto: fuente.texto,
          fuente: fuente.fuente,
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Cerrar'),
          ),
        ],
      ),
    ),
    child: Text('Ver cita ${fuente.citaId}'),
  );
}

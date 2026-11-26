import 'package:flutter/material.dart';

import '../../domain/respuesta_documental.dart';
import 'async_result.dart';
import 'pasaje_documental.dart';
import 'source_link.dart';
import '../theme.dart';

class RespuestaDocumentalView extends StatelessWidget {
  const RespuestaDocumentalView({
    super.key,
    required this.respuesta,
    this.mostrarFuentes = false,
  });

  final RespuestaDocumental respuesta;
  final bool mostrarFuentes;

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
        Text(
          'Respuesta con fuentes',
          style: Theme.of(context).textTheme.titleLarge?.copyWith(
            fontWeight: FontWeight.w700,
            color: WillakuyColors.navy,
          ),
        ),
        const SizedBox(height: 8),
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
                  SelectableText(
                    afirmacion.texto,
                    style: Theme.of(
                      context,
                    ).textTheme.bodyLarge?.copyWith(height: 1.6),
                  ),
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
        if (mostrarFuentes) ...[
          const SizedBox(height: 8),
          for (final fuente in respuesta.fuentes.values)
            _FuenteCard(fuente: fuente),
        ],
      ],
    );
  }
}

class EvidenciaDisponible extends StatelessWidget {
  const EvidenciaDisponible({
    super.key,
    required this.fuentes,
    this.mostrarPasajes = false,
  });

  final Iterable<FuenteRespuesta> fuentes;
  final bool mostrarPasajes;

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
      if (mostrarPasajes) ...[
        const SizedBox(height: 16),
        for (final fuente in fuentes) _FuenteCard(fuente: fuente),
      ],
    ],
  );
}

class _FuenteCard extends StatelessWidget {
  const _FuenteCard({required this.fuente});
  final FuenteRespuesta fuente;

  @override
  Widget build(BuildContext context) => Container(
    margin: const EdgeInsets.only(bottom: 16),
    padding: const EdgeInsets.all(20),
    decoration: BoxDecoration(
      color: WillakuyColors.pale,
      borderRadius: BorderRadius.circular(16),
      border: Border.all(color: WillakuyColors.line),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'FUENTE ${fuente.citaId}',
          style: Theme.of(context).textTheme.labelSmall?.copyWith(
            color: WillakuyColors.steel,
            letterSpacing: 1.5,
            fontWeight: FontWeight.w700,
          ),
        ),
        const SizedBox(height: 10),
        Text(
          fuente.titulo,
          style: Theme.of(
            context,
          ).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
        ),
        const SizedBox(height: 6),
        Text('Página ${fuente.pagina}'),
        const Divider(height: 28),
        SelectableText(
          fuente.texto,
          style: Theme.of(context).textTheme.bodyMedium?.copyWith(height: 1.6),
        ),
        const SizedBox(height: 12),
        SourceLink(uri: fuente.fuente, label: 'Abrir PDF'),
      ],
    ),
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

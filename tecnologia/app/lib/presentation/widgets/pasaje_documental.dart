import 'package:flutter/material.dart';

import 'source_link.dart';

class PasajeDocumental extends StatelessWidget {
  const PasajeDocumental({
    super.key,
    required this.titulo,
    required this.pagina,
    required this.texto,
    required this.fuente,
    this.identidad,
  });

  final String titulo;
  final int pagina;
  final String texto;
  final Uri fuente;
  final ({String id, String version})? identidad;

  @override
  Widget build(BuildContext context) => Column(
    mainAxisSize: MainAxisSize.min,
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(titulo, style: Theme.of(context).textTheme.titleMedium),
      const SizedBox(height: 8),
      Text('Página $pagina'),
      if (identidad case final datos?) ...[
        const SizedBox(height: 8),
        Text('Documento ID ${datos.id}'),
        Semantics(
          label: 'Versión ${datos.version}',
          excludeSemantics: true,
          child: SelectableText(
            'Versión ${datos.version}',
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ),
      ],
      const SizedBox(height: 12),
      Semantics(
        label: texto,
        excludeSemantics: true,
        child: SelectableText(texto),
      ),
      const SizedBox(height: 16),
      SourceLink(uri: fuente),
    ],
  );
}

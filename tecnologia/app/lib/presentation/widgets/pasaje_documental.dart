import 'package:flutter/material.dart';

import 'source_link.dart';

class PasajeDocumental extends StatelessWidget {
  const PasajeDocumental({
    super.key,
    required this.titulo,
    required this.pagina,
    required this.texto,
    required this.fuente,
  });

  final String titulo;
  final int pagina;
  final String texto;
  final Uri fuente;

  @override
  Widget build(BuildContext context) => Column(
    mainAxisSize: MainAxisSize.min,
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(titulo, style: Theme.of(context).textTheme.titleMedium),
      const SizedBox(height: 8),
      Text('Página $pagina'),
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

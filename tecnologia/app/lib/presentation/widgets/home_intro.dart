import 'package:flutter/material.dart';
import '../theme.dart';
import 'source_link.dart';

final sidwariUrl = Uri.parse('https://sidwari.dreayacucho.gob.pe/seguimiento');

class HomeIntro extends StatelessWidget {
  const HomeIntro({super.key, required this.composer});
  final Widget composer;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, size) {
      final wide = size.maxWidth >= 850;
      final text = Theme.of(context).textTheme;
      final title = TextStyle(
        fontFamily: 'RobotoLocal',
        fontWeight: FontWeight.w700,
        fontSize: wide ? 48 : 30,
        height: 1.12,
        letterSpacing: wide ? -1.8 : -.7,
      );
      final content = Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'CONSULTA DOCUMENTAL',
            style: text.labelSmall?.copyWith(
              color: WillakuyColors.muted,
              letterSpacing: 2,
              fontWeight: FontWeight.w700,
            ),
          ),
          const SizedBox(height: 18),
          Text(
            wide ? 'Información clara.' : 'Encuentra tu',
            style: title.copyWith(color: WillakuyColors.navy),
          ),
          Text(
            wide ? 'Fuentes a tu alcance.' : 'próxima respuesta.',
            style: title.copyWith(color: WillakuyColors.steel),
          ),
          const SizedBox(height: 20),
          Text(
            'Consulta documentos y comprueba cada respuesta en su fuente.',
            style: text.bodyLarge?.copyWith(
              color: WillakuyColors.muted,
              height: 1.5,
            ),
          ),
          const SizedBox(height: 28),
          composer,
        ],
      );
      return wide
          ? Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(child: content),
                const SizedBox(width: 44),
                const SizedBox(width: 272, child: _EvidenceIllustration()),
              ],
            )
          : content;
    },
  );
}

class _EvidenceIllustration extends StatelessWidget {
  const _EvidenceIllustration();
  @override
  Widget build(BuildContext context) => Semantics(
    label: 'Consulta con evidencia. Cada respuesta, con su fuente.',
    excludeSemantics: true,
    child: Container(
      padding: const EdgeInsets.all(28),
      decoration: BoxDecoration(
        color: WillakuyColors.navy,
        borderRadius: BorderRadius.circular(20),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Consulta con\nevidencia',
            style: TextStyle(
              fontSize: 28,
              height: 1.15,
              fontWeight: FontWeight.w700,
              color: Colors.white,
            ),
          ),
          const SizedBox(height: 28),
          Center(
            child: Container(
              width: 150,
              padding: const EdgeInsets.all(22),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(12),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Icon(
                    Icons.description_outlined,
                    color: WillakuyColors.navy,
                    size: 30,
                  ),
                  const SizedBox(height: 20),
                  for (final width in [104.0, 84.0, 96.0, 64.0]) ...[
                    Container(
                      width: width,
                      height: 5,
                      decoration: BoxDecoration(
                        color: WillakuyColors.line,
                        borderRadius: BorderRadius.circular(3),
                      ),
                    ),
                    const SizedBox(height: 12),
                  ],
                  const SizedBox(height: 8),
                  Container(
                    width: 68,
                    height: 22,
                    decoration: BoxDecoration(
                      color: WillakuyColors.pale,
                      borderRadius: BorderRadius.circular(6),
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 28),
          const Text(
            'Cada respuesta, con su fuente.',
            style: TextStyle(color: Colors.white, height: 1.5),
          ),
        ],
      ),
    ),
  );
}

class HomeGuide extends StatelessWidget {
  const HomeGuide({super.key, this.onPlazas});
  final VoidCallback? onPlazas;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      const Divider(height: 48),
      Text(
        'De tu pregunta al documento',
        style: Theme.of(context).textTheme.titleLarge?.copyWith(
          fontWeight: FontWeight.w700,
          color: WillakuyColors.navy,
        ),
      ),
      const SizedBox(height: 20),
      LayoutBuilder(
        builder: (context, size) {
          final steps = [
            _step(
              context,
              '01',
              'Pregunta',
              'Escribe tu duda o una referencia documental.',
            ),
            _step(
              context,
              '02',
              'Revisa',
              'Lee la respuesta o los fragmentos recuperados.',
            ),
            _step(
              context,
              '03',
              'Comprueba',
              'Abre la fuente y contrasta la página citada.',
            ),
          ];
          return size.maxWidth >= 700
              ? Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    for (var i = 0; i < steps.length; i++) ...[
                      if (i > 0) const SizedBox(width: 24),
                      Expanded(child: steps[i]),
                    ],
                  ],
                )
              : Column(
                  children: [
                    for (final step in steps) ...[
                      step,
                      const SizedBox(height: 18),
                    ],
                  ],
                );
        },
      ),
      const Divider(height: 40),
      Wrap(
        spacing: 16,
        runSpacing: 12,
        children: [
          if (onPlazas != null)
            FilledButton.icon(
              onPressed: onPlazas,
              icon: const Icon(Icons.work_outline, size: 20),
              label: const Text('Consultar plazas'),
            ),
          SourceLink(uri: sidwariUrl, label: 'Ir a SIDWARI', showUrl: false),
        ],
      ),
      const SizedBox(height: 12),
      Text(
        'SIDWARI abre el seguimiento de expedientes en el sitio oficial de la DREA.',
        style: Theme.of(
          context,
        ).textTheme.bodySmall?.copyWith(color: WillakuyColors.muted),
      ),
    ],
  );

  Widget _step(
    BuildContext context,
    String number,
    String title,
    String detail,
  ) => Row(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Container(
        padding: const EdgeInsets.all(10),
        decoration: BoxDecoration(
          color: WillakuyColors.pale,
          borderRadius: BorderRadius.circular(10),
        ),
        child: Text(
          number,
          style: const TextStyle(
            color: WillakuyColors.steel,
            fontWeight: FontWeight.w700,
          ),
        ),
      ),
      const SizedBox(width: 12),
      Expanded(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              title,
              style: Theme.of(
                context,
              ).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 6),
            Text(
              detail,
              style: const TextStyle(color: WillakuyColors.muted, height: 1.5),
            ),
          ],
        ),
      ),
    ],
  );
}

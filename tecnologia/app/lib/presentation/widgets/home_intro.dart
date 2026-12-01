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
            wide ? 'Información clara. /' : 'Encuentra tu',
            style: title.copyWith(color: WillakuyColors.navy),
          ),
          Text(
            wide ? 'Fuentes a tu alcance.' : 'próxima respuesta.',
            style: title.copyWith(color: WillakuyColors.steel),
          ),
          const SizedBox(height: 14),
          Text(
            'Consulta documentos y encuentra publicaciones.',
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
              width: 166,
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

class RecentPublications extends StatelessWidget {
  const RecentPublications({super.key, this.onPlazas, this.listado});
  final Widget? listado;
  final VoidCallback? onPlazas;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      const Divider(height: 48),
      Text(
        'Publicaciones recientes',
        style: Theme.of(context).textTheme.titleLarge?.copyWith(
          fontWeight: FontWeight.w700,
          color: WillakuyColors.navy,
        ),
      ),
      const SizedBox(height: 20),
      if (listado != null)
        listado!
      else
        Container(
          padding: const EdgeInsets.symmetric(vertical: 24),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: WillakuyColors.pale,
                  borderRadius: BorderRadius.circular(10),
                ),
                child: const Icon(
                  Icons.description_outlined,
                  color: WillakuyColors.navy,
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Aún no hay publicaciones para mostrar.',
                      style: Theme.of(context).textTheme.titleSmall?.copyWith(
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const SizedBox(height: 8),
                    const Text(
                      'Puedes realizar una consulta o revisar las plazas disponibles.',
                      style: TextStyle(
                        color: WillakuyColors.muted,
                        height: 1.5,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      const Divider(height: 32),
      Wrap(
        spacing: 16,
        runSpacing: 12,
        children: [
          if (onPlazas != null)
            FilledButton.icon(
              onPressed: onPlazas,
              icon: const Icon(Icons.search, size: 20),
              label: const Text('Consultar plazas'),
            ),
          SourceLink(
            uri: sidwariUrl,
            label: 'Ir a SIDWARI',
            showUrl: false,
            outlined: true,
          ),
        ],
      ),
    ],
  );
}

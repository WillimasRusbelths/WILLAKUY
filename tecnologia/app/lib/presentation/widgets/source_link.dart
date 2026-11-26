import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

class SourceLink extends StatelessWidget {
  const SourceLink({
    super.key,
    required this.uri,
    this.label = 'Abrir fuente',
    this.showUrl = true,
  });
  final Uri uri;
  final String label;
  final bool showUrl;

  Future<void> _open(BuildContext context) async {
    bool opened;
    try {
      opened = await launchUrl(uri, mode: LaunchMode.externalApplication);
    } catch (_) {
      opened = false;
    }
    if (!opened && context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('No se pudo abrir la fuente. Copia el enlace.'),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      TextButton.icon(
        onPressed: () => _open(context),
        icon: const Icon(Icons.open_in_new, size: 18),
        label: Text(label),
      ),
      if (showUrl)
        Semantics(
          label: uri.toString(),
          excludeSemantics: true,
          child: SelectableText(
            uri.toString(),
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ),
    ],
  );
}

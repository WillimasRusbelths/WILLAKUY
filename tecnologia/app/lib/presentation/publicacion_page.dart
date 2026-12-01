import 'package:flutter/material.dart';
import '../domain/catalogo_repository.dart';
import '../domain/respuesta_documental.dart';
import 'theme.dart';
import 'widgets/seguir_publicacion.dart';
import 'widgets/async_result.dart';
import 'widgets/source_link.dart';

class PublicacionPage extends StatefulWidget {
  const PublicacionPage({
    super.key,
    required this.repository,
    this.id,
    this.cita,
  }) : assert(id != null || cita != null);
  final CatalogoRepository repository;
  final String? id;
  final FuenteRespuesta? cita;
  @override
  State<PublicacionPage> createState() => _PublicacionPageState();
}

class _PublicacionPageState extends State<PublicacionPage> {
  late Future<Publicacion> _future;
  @override
  void initState() {
    super.initState();
    _cargar();
  }

  void _cargar() {
    final cita = widget.cita;
    _future = watchResult(
      Future.sync(
        () => widget.id != null
            ? widget.repository.detalle(widget.id!)
            : widget.repository.desdeDocumento(cita!.documentoId, cita.version),
      ),
    );
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Publicación')),
    body: SafeArea(
      child: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 1000),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  if (widget.cita case final cita?)
                    Container(
                      padding: const EdgeInsets.all(20),
                      margin: const EdgeInsets.only(bottom: 24),
                      decoration: BoxDecoration(
                        color: WillakuyColors.pale,
                        borderRadius: BorderRadius.circular(16),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Fuente de la consulta · Página ${cita.pagina}',
                            style: Theme.of(context).textTheme.titleSmall,
                          ),
                          const SizedBox(height: 8),
                          SelectableText(cita.texto),
                          const SizedBox(height: 8),
                          SourceLink(
                            uri: cita.fuente,
                            label: 'Abrir PDF citado',
                          ),
                        ],
                      ),
                    ),
                  AsyncResult<Publicacion>(
                    future: _future,
                    onRetry: () => setState(_cargar),
                    builder: (p) => _ficha(context, p),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    ),
  );

  Widget _ficha(BuildContext context, Publicacion p) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Text(
        p.tipo,
        style: const TextStyle(
          color: WillakuyColors.steel,
          fontWeight: FontWeight.w700,
        ),
      ),
      const SizedBox(height: 12),
      Text(
        p.titulo,
        style: Theme.of(
          context,
        ).textTheme.headlineMedium?.copyWith(fontWeight: FontWeight.w700),
      ),
      const SizedBox(height: 20),
      Wrap(
        spacing: 24,
        runSpacing: 12,
        children: [
          Text('Publicado: ${p.fecha}'),
          if (p.ugel != null) Text(p.ugel!),
        ],
      ),
      if (widget.cita != null && widget.cita!.version != p.version) ...[
        const SizedBox(height: 16),
        const Text(
          'La publicación tiene otra versión. La fuente citada se conserva arriba para comprobar la respuesta.',
        ),
      ],
      const SizedBox(height: 24),
      SourceLink(
        uri: p.fuente,
        label: 'Abrir fuente de la publicación',
        outlined: true,
      ),
      SeguirPublicacion(publicacion: p),
      const SizedBox(height: 32),
      const Divider(),
      const SizedBox(height: 20),
      Text(
        'Publicaciones relacionadas',
        style: Theme.of(
          context,
        ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w700),
      ),
      const SizedBox(height: 16),
      if (p.relacionadas.isEmpty)
        const EmptyResult(message: 'No hay publicaciones relacionadas.')
      else
        for (final item in p.relacionadas)
          Card(
            child: ListTile(
              contentPadding: const EdgeInsets.all(16),
              leading: const Icon(Icons.description_outlined),
              title: Text(item.titulo),
              subtitle: Text('${item.tipo} · ${item.fecha}'),
              trailing: const Icon(Icons.chevron_right),
              onTap: () => Navigator.of(context).push(
                MaterialPageRoute<void>(
                  builder: (_) => PublicacionPage(
                    repository: widget.repository,
                    id: item.id,
                  ),
                ),
              ),
            ),
          ),
    ],
  );
}

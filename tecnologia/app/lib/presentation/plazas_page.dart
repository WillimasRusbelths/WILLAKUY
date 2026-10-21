import 'package:flutter/material.dart';

import '../domain/consulta_repository.dart';
import 'widgets/async_result.dart';
import 'widgets/source_link.dart';

class PlazasPage extends StatefulWidget {
  const PlazasPage({super.key, required this.repository});
  final ConsultaRepository repository;

  @override
  State<PlazasPage> createState() => _PlazasPageState();
}

class _PlazasPageState extends State<PlazasPage> {
  String? _ugel;
  int _pagina = 1;
  late Future<(List<String>, PaginaPlazas)> _future;

  @override
  void initState() {
    super.initState();
    _future = watchResult(_load());
  }

  Future<(List<String>, PaginaPlazas)> _load() async {
    final results = await Future.wait<Object>([
      widget.repository.catalogos(),
      widget.repository.plazas(ugel: _ugel, pagina: _pagina),
    ]);
    return (results[0] as List<String>, results[1] as PaginaPlazas);
  }

  void _reload() => setState(() {
    _future = watchResult(_load());
  });

  @override
  Widget build(BuildContext context) => ListView(
    padding: const EdgeInsets.all(24),
    children: [
      Text(
        'Encuentra una oportunidad',
        style: Theme.of(context).textTheme.headlineSmall,
      ),
      const SizedBox(height: 8),
      const Text(
        'Consulta plazas vigentes y comprueba los detalles en su fuente.',
      ),
      const SizedBox(height: 24),
      AsyncResult<(List<String>, PaginaPlazas)>(
        future: _future,
        onRetry: _reload,
        builder: (data) {
          final (catalogos, listado) = data;
          final ugels = {...catalogos, if (_ugel != null) _ugel!}.toList()
            ..sort();
          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              DropdownButtonFormField<String>(
                key: ValueKey('ugel-${_ugel ?? "todas"}'),
                initialValue: _ugel ?? '',
                isExpanded: true,
                decoration: const InputDecoration(
                  labelText: 'UGEL',
                  border: OutlineInputBorder(),
                ),
                items: [
                  const DropdownMenuItem(
                    value: '',
                    child: Text('Todas las UGEL'),
                  ),
                  ...ugels.map(
                    (ugel) => DropdownMenuItem(value: ugel, child: Text(ugel)),
                  ),
                ],
                onChanged: (value) => setState(() {
                  _ugel = value == '' ? null : value;
                  _pagina = 1;
                  _future = watchResult(_load());
                }),
              ),
              const SizedBox(height: 20),
              Text(
                '${listado.total} plazas encontradas',
                style: Theme.of(context).textTheme.labelLarge,
              ),
              const SizedBox(height: 12),
              if (listado.plazas.isEmpty)
                const EmptyResult(message: 'No hay plazas para este filtro.')
              else
                ...listado.plazas.map(
                  (plaza) => Card(
                    margin: const EdgeInsets.only(bottom: 12),
                    child: Padding(
                      padding: const EdgeInsets.all(20),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            plaza.cargo,
                            style: Theme.of(context).textTheme.titleMedium,
                          ),
                          const SizedBox(height: 6),
                          Text(plaza.institucion),
                          const SizedBox(height: 6),
                          Text('${plaza.ugel} · ${plaza.estado}'),
                          Text('Cierre: ${plaza.fechaCierre}'),
                          const SizedBox(height: 12),
                          OutlinedButton(
                            onPressed: () => Navigator.of(context).push<void>(
                              MaterialPageRoute(
                                builder: (_) => PlazaDetailPage(
                                  repository: widget.repository,
                                  id: plaza.id,
                                ),
                              ),
                            ),
                            child: const Text('Ver detalle'),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              const SizedBox(height: 12),
              Wrap(
                alignment: WrapAlignment.spaceBetween,
                spacing: 12,
                runSpacing: 8,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  Text('Página ${listado.pagina}'),
                  Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      IconButton(
                        tooltip: 'Página anterior',
                        onPressed: _pagina > 1
                            ? () => setState(() {
                                _pagina--;
                                _future = watchResult(_load());
                              })
                            : null,
                        icon: const Icon(Icons.chevron_left),
                      ),
                      IconButton(
                        tooltip: 'Página siguiente',
                        onPressed: listado.tieneSiguiente
                            ? () => setState(() {
                                _pagina++;
                                _future = watchResult(_load());
                              })
                            : null,
                        icon: const Icon(Icons.chevron_right),
                      ),
                    ],
                  ),
                ],
              ),
            ],
          );
        },
      ),
    ],
  );
}

class PlazaDetailPage extends StatefulWidget {
  const PlazaDetailPage({
    super.key,
    required this.repository,
    required this.id,
  });
  final ConsultaRepository repository;
  final String id;

  @override
  State<PlazaDetailPage> createState() => _PlazaDetailPageState();
}

class _PlazaDetailPageState extends State<PlazaDetailPage> {
  late Future<Plaza> _future;

  @override
  void initState() {
    super.initState();
    _future = watchResult(widget.repository.detalle(widget.id));
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Detalle de la plaza')),
    body: Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 900),
        child: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            AsyncResult<Plaza>(
              future: _future,
              onRetry: () => setState(() {
                _future = watchResult(widget.repository.detalle(widget.id));
              }),
              builder: (plaza) => Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    plaza.cargo,
                    style: Theme.of(context).textTheme.headlineSmall,
                  ),
                  const SizedBox(height: 16),
                  Text(
                    plaza.institucion,
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                  const SizedBox(height: 12),
                  Text('Código: ${plaza.codigo}'),
                  Text('UGEL: ${plaza.ugel}'),
                  Text('Estado: ${plaza.estado}'),
                  Text('Publicación: ${plaza.fechaPublicacion}'),
                  Text('Cierre: ${plaza.fechaCierre}'),
                  const SizedBox(height: 24),
                  const Text(
                    'Comprueba la información en el documento de origen.',
                  ),
                  const SizedBox(height: 8),
                  SourceLink(uri: plaza.fuente),
                ],
              ),
            ),
          ],
        ),
      ),
    ),
  );
}

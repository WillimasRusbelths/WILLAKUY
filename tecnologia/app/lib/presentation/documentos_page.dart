import 'package:flutter/material.dart';

import '../domain/consulta_repository.dart';
import 'widgets/async_result.dart';
import 'widgets/source_link.dart';

class DocumentosPage extends StatefulWidget {
  const DocumentosPage({super.key, required this.repository});
  final ConsultaRepository repository;

  @override
  State<DocumentosPage> createState() => _DocumentosPageState();
}

class _DocumentosPageState extends State<DocumentosPage> {
  final _controller = TextEditingController();
  final _formKey = GlobalKey<FormState>();
  Future<List<Fragmento>>? _future;
  String _ultimaConsulta = '';

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _buscar() {
    if (!_formKey.currentState!.validate()) return;
    FocusScope.of(context).unfocus();
    setState(() {
      _ultimaConsulta = _controller.text.trim();
      _future = watchResult(widget.repository.buscar(_ultimaConsulta));
    });
  }

  @override
  Widget build(BuildContext context) => ListView(
    padding: const EdgeInsets.all(24),
    children: [
      Text(
        'Consulta los documentos',
        style: Theme.of(context).textTheme.headlineSmall,
      ),
      const SizedBox(height: 8),
      const Text('Busca evidencia y revisa el texto en su página de origen.'),
      const SizedBox(height: 24),
      Form(
        key: _formKey,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            TextFormField(
              controller: _controller,
              maxLength: 500,
              textInputAction: TextInputAction.search,
              decoration: const InputDecoration(
                labelText: 'Consulta documental',
                hintText: '¿Qué requisitos se indican para postular?',
                border: OutlineInputBorder(),
              ),
              validator: (value) => value == null || value.trim().isEmpty
                  ? 'Escribe una consulta.'
                  : null,
              onFieldSubmitted: (_) => _buscar(),
            ),
            const SizedBox(height: 8),
            Align(
              alignment: Alignment.centerRight,
              child: FilledButton.icon(
                onPressed: _buscar,
                icon: const Icon(Icons.search),
                label: const Text('Buscar evidencia'),
              ),
            ),
          ],
        ),
      ),
      const SizedBox(height: 24),
      if (_future == null)
        const EmptyResult(
          message: 'Escribe tu consulta para buscar evidencia documental.',
        )
      else ...[
        Text(
          'Resultados para: $_ultimaConsulta',
          style: Theme.of(context).textTheme.titleSmall,
        ),
        const SizedBox(height: 12),
        AsyncResult<List<Fragmento>>(
          future: _future!,
          onRetry: () => setState(() {
            _future = watchResult(widget.repository.buscar(_ultimaConsulta));
          }),
          builder: (resultados) {
            if (resultados.isEmpty) {
              return const EmptyResult(
                message: 'No hay evidencia disponible para esta consulta.',
              );
            }
            return Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Text(
                  'Fragmentos recuperados. Consulta las fuentes para comprobar su contexto.',
                ),
                const SizedBox(height: 12),
                ...resultados.map(
                  (fragmento) => Card(
                    margin: const EdgeInsets.only(bottom: 16),
                    child: Padding(
                      padding: const EdgeInsets.all(20),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            fragmento.titulo,
                            style: Theme.of(context).textTheme.titleMedium,
                          ),
                          const SizedBox(height: 8),
                          Text('Página ${fragmento.pagina}'),
                          const SizedBox(height: 12),
                          Semantics(
                            label: fragmento.texto,
                            excludeSemantics: true,
                            child: SelectableText(fragmento.texto),
                          ),
                          const SizedBox(height: 16),
                          SourceLink(uri: fragmento.fuente),
                        ],
                      ),
                    ),
                  ),
                ),
              ],
            );
          },
        ),
      ],
    ],
  );
}

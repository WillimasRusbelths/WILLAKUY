import 'package:flutter/material.dart';

import '../domain/asistente_plazas_repository.dart';
import '../domain/consulta_repository.dart';
import 'widgets/async_result.dart';
import 'widgets/source_link.dart';

class AsistentePlazasPage extends StatefulWidget {
  const AsistentePlazasPage({super.key, required this.repository});

  final AsistentePlazasRepository repository;

  @override
  State<AsistentePlazasPage> createState() => _AsistentePlazasPageState();
}

class _AsistentePlazasPageState extends State<AsistentePlazasPage>
    with AutomaticKeepAliveClientMixin<AsistentePlazasPage> {
  final _controller = TextEditingController();
  final _formKey = GlobalKey<FormState>();
  Future<RespuestaAsistentePlazas>? _resultado;
  String _consultaEnviada = '';
  bool _pendiente = false;

  @override
  bool get wantKeepAlive => true;

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _consultar() {
    if (_pendiente || _formKey.currentState?.validate() != true) return;
    _enviar(_controller.text.trim());
  }

  void _enviar(String consulta) {
    if (!mounted || _pendiente) return;
    FocusScope.of(context).unfocus();
    setState(() {
      _pendiente = true;
      _consultaEnviada = consulta;
      _resultado = watchResult(
        Future<RespuestaAsistentePlazas>.sync(
          () => widget.repository.consultarPlazas(consulta),
        ).whenComplete(() {
          if (mounted) setState(() => _pendiente = false);
        }),
      );
    });
  }

  @override
  Widget build(BuildContext context) {
    super.build(context);
    final resultado = _resultado;
    final consulta = _consultaEnviada;
    return ListView(
      padding: const EdgeInsets.all(24),
      children: [
        Text(
          'Asistente de plazas',
          style: Theme.of(context).textTheme.headlineSmall,
        ),
        const SizedBox(height: 8),
        const Text(
          'Prueba «¿Qué plazas vigentes hay?» o «¿Qué UGEL están disponibles?»',
        ),
        const SizedBox(height: 24),
        Form(
          key: _formKey,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              TextFormField(
                controller: _controller,
                enabled: !_pendiente,
                maxLength: 500,
                textInputAction: TextInputAction.search,
                decoration: const InputDecoration(
                  labelText: 'Consulta de plazas',
                  border: OutlineInputBorder(),
                ),
                validator: (value) {
                  final consulta = value?.trim() ?? '';
                  if (consulta.isEmpty) return 'Escribe una consulta.';
                  if (consulta.runes.length > 500) {
                    return 'Escribe una consulta de hasta 500 caracteres.';
                  }
                  return null;
                },
                onFieldSubmitted: (_) => _consultar(),
              ),
              const SizedBox(height: 8),
              Align(
                alignment: Alignment.centerRight,
                child: FilledButton.icon(
                  onPressed: _pendiente ? null : _consultar,
                  icon: const Icon(Icons.search),
                  label: const Text('Consultar plazas'),
                ),
              ),
            ],
          ),
        ),
        if (resultado != null) ...[
          const SizedBox(height: 24),
          Text(
            'Resultados para: $consulta',
            style: Theme.of(context).textTheme.titleSmall,
          ),
          const SizedBox(height: 12),
          AsyncResult<RespuestaAsistentePlazas>(
            key: ValueKey(resultado),
            future: resultado,
            onRetry: () {
              if (identical(resultado, _resultado)) _enviar(consulta);
            },
            builder: (respuesta) => _RespuestaPlazas(respuesta: respuesta),
          ),
        ],
      ],
    );
  }
}

class _RespuestaPlazas extends StatelessWidget {
  const _RespuestaPlazas({required this.respuesta});

  final RespuestaAsistentePlazas respuesta;

  @override
  Widget build(BuildContext context) => switch (respuesta) {
    AsistenteNoSoportada() => const EmptyResult(
      message:
          'El asistente admite consultas de plazas vigentes, UGEL y detalle por ID.',
    ),
    AsistenteCatalogos(:final ugels) when ugels.isEmpty => const EmptyResult(
      message: 'No hay UGEL disponibles.',
    ),
    AsistenteCatalogos(:final ugels) => Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('UGEL disponibles · Fuente: SQL'),
        const SizedBox(height: 8),
        for (final ugel in ugels) Text(ugel),
      ],
    ),
    AsistenteListado(:final pagina) when pagina.plazas.isEmpty =>
      const EmptyResult(message: 'No hay plazas vigentes para esta consulta.'),
    AsistenteListado(:final pagina) => Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text('Plazas encontradas: ${pagina.total} · Fuente: SQL'),
        if (pagina.tieneSiguiente)
          Text(
            'Se muestran ${pagina.plazas.length}. Consulta el resto en Plazas.',
          ),
        const SizedBox(height: 8),
        for (final plaza in pagina.plazas) _FichaPlaza(plaza: plaza),
      ],
    ),
    AsistenteDetalle(:final plaza) => Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const Text('Fuente: SQL'),
        _FichaPlaza(plaza: plaza),
      ],
    ),
  };
}

class _FichaPlaza extends StatelessWidget {
  const _FichaPlaza({required this.plaza});

  final Plaza plaza;

  @override
  Widget build(BuildContext context) => Card(
    margin: const EdgeInsets.only(bottom: 12),
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(plaza.cargo, style: Theme.of(context).textTheme.titleMedium),
          Text(plaza.institucion),
          Text('Código: ${plaza.codigo}'),
          Text('UGEL: ${plaza.ugel}'),
          Text('Estado: ${plaza.estado}'),
          Text('Publicación: ${plaza.fechaPublicacion}'),
          Text('Cierre: ${plaza.fechaCierre}'),
          SourceLink(uri: plaza.fuente),
        ],
      ),
    ),
  );
}

import 'package:flutter/material.dart';

import '../domain/consulta_repository.dart';
import 'formato.dart';
import 'theme.dart';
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

  void _irAPagina(int pagina) => setState(() {
    _pagina = pagina;
    _future = watchResult(_load());
  });

  void _abrir(Plaza plaza) => Navigator.of(context).push<void>(
    MaterialPageRoute(
      builder: (_) =>
          PlazaDetailPage(repository: widget.repository, id: plaza.id),
    ),
  );

  @override
  Widget build(BuildContext context) => ListView(
    padding: EdgeInsets.all(MediaQuery.sizeOf(context).width < 760 ? 20 : 40),
    children: [
      const _Encabezado(
        antetitulo: 'PLAZAS VIGENTES',
        titulo: 'Encuentra una oportunidad.',
        descripcion:
            'Consulta plazas vigentes y comprueba los detalles en su fuente.',
      ),
      const SizedBox(height: 28),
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
              Container(
                padding: const EdgeInsets.all(20),
                decoration: BoxDecoration(
                  color: WillakuyColors.pale,
                  borderRadius: BorderRadius.circular(20),
                ),
                child: DropdownButtonFormField<String>(
                  key: ValueKey('ugel-${_ugel ?? "todas"}'),
                  initialValue: _ugel ?? '',
                  isExpanded: true,
                  decoration: const InputDecoration(
                    labelText: 'UGEL',
                    prefixIcon: Icon(Icons.place_outlined),
                  ),
                  items: [
                    const DropdownMenuItem(
                      value: '',
                      child: Text('Todas las UGEL'),
                    ),
                    ...ugels.map(
                      (ugel) =>
                          DropdownMenuItem(value: ugel, child: Text(ugel)),
                    ),
                  ],
                  onChanged: (value) => setState(() {
                    _ugel = value == '' ? null : value;
                    _pagina = 1;
                    _future = watchResult(_load());
                  }),
                ),
              ),
              const SizedBox(height: 24),
              // Nodo propio para que el total se anuncie al cambiar el filtro.
              Semantics(
                container: true,
                liveRegion: true,
                child: Text(
                  contar(
                    listado.total,
                    'plaza encontrada',
                    'plazas encontradas',
                  ),
                  style: const TextStyle(
                    fontWeight: FontWeight.w700,
                    fontSize: 16,
                  ),
                ),
              ),
              const SizedBox(height: 16),
              if (listado.plazas.isEmpty)
                const EmptyResult(message: 'No hay plazas para este filtro.')
              else
                LayoutBuilder(
                  builder: (context, size) => Wrap(
                    spacing: 16,
                    runSpacing: 16,
                    children: [
                      for (final plaza in listado.plazas)
                        SizedBox(
                          width: size.maxWidth >= 850
                              ? (size.maxWidth - 16) / 2
                              : size.maxWidth,
                          child: _TarjetaPlaza(
                            plaza: plaza,
                            onAbrir: () => _abrir(plaza),
                          ),
                        ),
                    ],
                  ),
                ),
              const SizedBox(height: 24),
              Wrap(
                alignment: WrapAlignment.spaceBetween,
                spacing: 16,
                runSpacing: 12,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  Text('Página ${listado.pagina}'),
                  Wrap(
                    spacing: 12,
                    runSpacing: 12,
                    children: [
                      Tooltip(
                        message: 'Página anterior',
                        child: OutlinedButton.icon(
                          onPressed: _pagina > 1
                              ? () => _irAPagina(_pagina - 1)
                              : null,
                          icon: const Icon(Icons.chevron_left),
                          label: const Text('Anterior'),
                        ),
                      ),
                      Tooltip(
                        message: 'Página siguiente',
                        child: OutlinedButton.icon(
                          onPressed: listado.tieneSiguiente
                              ? () => _irAPagina(_pagina + 1)
                              : null,
                          iconAlignment: IconAlignment.end,
                          icon: const Icon(Icons.chevron_right),
                          label: const Text('Siguiente'),
                        ),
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

class _Encabezado extends StatelessWidget {
  const _Encabezado({
    required this.antetitulo,
    required this.titulo,
    required this.descripcion,
  });
  final String antetitulo;
  final String titulo;
  final String descripcion;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(
        antetitulo,
        style: const TextStyle(
          fontSize: 13,
          color: WillakuyColors.steel,
          fontWeight: FontWeight.w700,
          letterSpacing: 1.2,
        ),
      ),
      const SizedBox(height: 12),
      Text(
        titulo,
        style: Theme.of(
          context,
        ).textTheme.headlineMedium?.copyWith(fontWeight: FontWeight.w700),
      ),
      const SizedBox(height: 12),
      Text(descripcion, style: const TextStyle(fontSize: 16)),
    ],
  );
}

class _TarjetaPlaza extends StatelessWidget {
  const _TarjetaPlaza({required this.plaza, required this.onAbrir});
  final Plaza plaza;
  final VoidCallback onAbrir;

  @override
  Widget build(BuildContext context) => Card(
    margin: EdgeInsets.zero,
    clipBehavior: Clip.antiAlias,
    child: InkWell(
      onTap: onAbrir,
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const Icon(Icons.work_outline, color: WillakuyColors.steel),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    plaza.codigo,
                    style: const TextStyle(
                      color: WillakuyColors.steel,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
                EstadoPlaza(estado: plaza.estado),
              ],
            ),
            const SizedBox(height: 18),
            Text(
              plaza.cargo,
              style: Theme.of(
                context,
              ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 6),
            Text(
              plaza.institucion,
              style: const TextStyle(color: WillakuyColors.muted),
            ),
            const SizedBox(height: 16),
            Wrap(
              spacing: 20,
              runSpacing: 8,
              children: [
                _Dato(icono: Icons.place_outlined, texto: plaza.ugel),
                _Dato(
                  icono: Icons.event_outlined,
                  texto: 'Cierra el ${fechaLegible(plaza.fechaCierre)}',
                  destacado: true,
                ),
              ],
            ),
            const SizedBox(height: 20),
            OutlinedButton(
              onPressed: onAbrir,
              child: const Text('Ver detalle'),
            ),
          ],
        ),
      ),
    ),
  );
}

class _Dato extends StatelessWidget {
  const _Dato({
    required this.icono,
    required this.texto,
    this.destacado = false,
  });
  final IconData icono;
  final String texto;
  final bool destacado;

  @override
  Widget build(BuildContext context) => Row(
    mainAxisSize: MainAxisSize.min,
    children: [
      Icon(icono, size: 18, color: WillakuyColors.muted),
      const SizedBox(width: 6),
      Flexible(
        child: Text(
          texto,
          style: TextStyle(
            color: destacado ? WillakuyColors.navy : WillakuyColors.ink,
            fontWeight: destacado ? FontWeight.w700 : FontWeight.w400,
          ),
        ),
      ),
    ],
  );
}

/// Etiqueta de estado con color además del texto, para no depender solo del color.
class EstadoPlaza extends StatelessWidget {
  const EstadoPlaza({super.key, required this.estado});
  final String estado;

  @override
  Widget build(BuildContext context) {
    final (fondo, texto) = switch (estado) {
      'VIGENTE' => (const Color(0xFFE3F3EA), const Color(0xFF1B6B43)),
      'VENCIDA' => (const Color(0xFFFFF1DB), const Color(0xFF8A5100)),
      _ => (WillakuyColors.pale, WillakuyColors.muted),
    };
    final etiqueta = estado.isEmpty
        ? estado
        : estado[0] + estado.substring(1).toLowerCase();
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: fondo,
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        etiqueta,
        style: TextStyle(
          color: texto,
          fontSize: 12,
          fontWeight: FontWeight.w700,
        ),
      ),
    );
  }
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
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          plaza.institucion,
                          style: const TextStyle(
                            color: WillakuyColors.steel,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                      EstadoPlaza(estado: plaza.estado),
                    ],
                  ),
                  const SizedBox(height: 12),
                  Text(
                    plaza.cargo,
                    style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 24),
                  Card(
                    margin: EdgeInsets.zero,
                    child: Padding(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 20,
                        vertical: 8,
                      ),
                      child: Column(
                        children: [
                          _Fila(
                            icono: Icons.tag,
                            etiqueta: 'Código',
                            valor: plaza.codigo,
                          ),
                          _Fila(
                            icono: Icons.place_outlined,
                            etiqueta: 'UGEL',
                            valor: plaza.ugel,
                          ),
                          _Fila(
                            icono: Icons.verified_outlined,
                            etiqueta: 'Estado',
                            valor: plaza.estado,
                          ),
                          _Fila(
                            icono: Icons.calendar_today_outlined,
                            etiqueta: 'Publicación',
                            valor: fechaLegible(plaza.fechaPublicacion),
                          ),
                          _Fila(
                            icono: Icons.event_outlined,
                            etiqueta: 'Cierre',
                            valor: fechaLegible(plaza.fechaCierre),
                            ultima: true,
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 24),
                  Container(
                    padding: const EdgeInsets.all(20),
                    decoration: BoxDecoration(
                      color: WillakuyColors.pale,
                      borderRadius: BorderRadius.circular(16),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Comprueba la información en el documento de origen.',
                          style: TextStyle(fontWeight: FontWeight.w700),
                        ),
                        const SizedBox(height: 12),
                        SourceLink(uri: plaza.fuente, outlined: true),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    ),
  );
}

class _Fila extends StatelessWidget {
  const _Fila({
    required this.icono,
    required this.etiqueta,
    required this.valor,
    this.ultima = false,
  });
  final IconData icono;
  final String etiqueta;
  final String valor;
  final bool ultima;

  // Cada fila es un nodo propio con "Etiqueta: valor"; sin esto Flutter Web
  // fusiona las filas en un solo texto y el lector de pantalla las lee juntas.
  @override
  Widget build(BuildContext context) => Semantics(
    container: true,
    label: '$etiqueta: $valor',
    excludeSemantics: true,
    child: _contenido(),
  );

  Widget _contenido() => Container(
    padding: const EdgeInsets.symmetric(vertical: 14),
    decoration: BoxDecoration(
      border: ultima
          ? null
          : const Border(bottom: BorderSide(color: WillakuyColors.line)),
    ),
    child: Row(
      children: [
        Icon(icono, size: 20, color: WillakuyColors.steel),
        const SizedBox(width: 12),
        Expanded(
          // Un solo texto conserva "Etiqueta: valor" para lectores de pantalla.
          child: Text.rich(
            TextSpan(
              children: [
                TextSpan(
                  text: '$etiqueta: ',
                  style: const TextStyle(color: WillakuyColors.muted),
                ),
                TextSpan(
                  text: valor,
                  style: const TextStyle(fontWeight: FontWeight.w700),
                ),
              ],
            ),
          ),
        ),
      ],
    ),
  );
}

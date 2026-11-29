import 'package:flutter/material.dart';
import '../domain/catalogo_repository.dart';
import 'publicacion_page.dart';
import 'formato.dart';
import 'theme.dart';
import 'widgets/async_result.dart';

class ExplorarPage extends StatefulWidget {
  const ExplorarPage({super.key, required this.repository});
  final CatalogoRepository repository;
  @override
  State<ExplorarPage> createState() => _ExplorarPageState();
}

class _ExplorarPageState extends State<ExplorarPage> {
  final _texto = TextEditingController();
  String? _tipo, _ugel;
  int? _anio;
  int _revision = 0;
  FiltroCatalogo _aplicado = const FiltroCatalogo();
  OpcionesCatalogo? _opciones;
  bool _pendiente = true;
  late Future<PaginaPublicaciones> _future;
  @override
  void initState() {
    super.initState();
    _cargar();
  }

  @override
  void dispose() {
    _texto.dispose();
    super.dispose();
  }

  void _cargar() {
    _pendiente = true;
    final filtro = _aplicado;
    _future = watchResult(
      Future(() async {
        final opciones = _opciones ?? await widget.repository.opciones();
        if (mounted) setState(() => _opciones = opciones);
        return widget.repository.listar(filtro);
      }).whenComplete(() {
        if (mounted) setState(() => _pendiente = false);
      }),
    );
  }

  void _buscar({bool limpiar = false}) {
    if (_pendiente) return;
    setState(() {
      if (limpiar) {
        _texto.clear();
        _tipo = null;
        _ugel = null;
        _anio = null;
        _revision++;
      }
      _aplicado = FiltroCatalogo(
        texto: _texto.text.trim(),
        tipo: _tipo,
        anio: _anio,
        ugel: _ugel,
      );
      _cargar();
    });
  }

  void _pagina(int p) {
    if (_pendiente) return;
    setState(() {
      _aplicado = _aplicado.enPagina(p);
      _cargar();
    });
  }

  @override
  Widget build(BuildContext context) => ListView(
    padding: EdgeInsets.all(MediaQuery.sizeOf(context).width < 760 ? 20 : 40),
    children: [
      Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1200),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text(
                'BIBLIOTECA DOCUMENTAL',
                style: TextStyle(
                  fontSize: 13,
                  color: WillakuyColors.steel,
                  fontWeight: FontWeight.w700,
                  letterSpacing: 1.2,
                ),
              ),
              const SizedBox(height: 12),
              Text(
                'Explora las publicaciones.',
                style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(height: 12),
              const Text(
                'Encuentra documentos y consulta su fuente original.',
                style: TextStyle(fontSize: 16),
              ),
              const SizedBox(height: 28),
              if (_opciones case final opciones?) _filtros(opciones),
              AsyncResult<PaginaPublicaciones>(
                future: _future,
                onRetry: () => setState(_cargar),
                builder: (pagina) => Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    const SizedBox(height: 24),
                    Text(
                      contar(
                        pagina.total,
                        'publicación encontrada',
                        'publicaciones encontradas',
                      ),
                      style: const TextStyle(
                        fontWeight: FontWeight.w700,
                        fontSize: 16,
                      ),
                    ),
                    const SizedBox(height: 16),
                    if (pagina.items.isEmpty)
                      const EmptyResult(
                        message:
                            'No encontramos publicaciones con estos filtros.',
                      )
                    else
                      LayoutBuilder(
                        builder: (context, size) => Wrap(
                          spacing: 16,
                          runSpacing: 16,
                          children: [
                            for (final p in pagina.items)
                              SizedBox(
                                width: size.maxWidth >= 850
                                    ? (size.maxWidth - 16) / 2
                                    : size.maxWidth,
                                child: _tarjeta(p),
                              ),
                          ],
                        ),
                      ),
                    const SizedBox(height: 24),
                    Wrap(
                      alignment: WrapAlignment.spaceBetween,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      spacing: 16,
                      runSpacing: 12,
                      children: [
                        Text('Página ${pagina.pagina}'),
                        Wrap(
                          spacing: 12,
                          runSpacing: 12,
                          children: [
                            OutlinedButton(
                              onPressed: _pendiente || pagina.pagina <= 1
                                  ? null
                                  : () => _pagina(pagina.pagina - 1),
                              child: const Text('Anterior'),
                            ),
                            OutlinedButton(
                              onPressed: _pendiente || !pagina.tieneSiguiente
                                  ? null
                                  : () => _pagina(pagina.pagina + 1),
                              child: const Text('Siguiente'),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    ],
  );
  Widget _filtros(OpcionesCatalogo opciones) => Container(
    padding: const EdgeInsets.all(20),
    decoration: BoxDecoration(
      color: WillakuyColors.pale,
      borderRadius: BorderRadius.circular(20),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        TextField(
          controller: _texto,
          textInputAction: TextInputAction.search,
          maxLength: 200,
          decoration: const InputDecoration(
            labelText: 'Buscar publicaciones',
            hintText: 'Título, número o palabra clave',
            prefixIcon: Icon(Icons.search),
            counterText: '',
          ),
          onSubmitted: (_) => _buscar(),
        ),
        const SizedBox(height: 16),
        LayoutBuilder(
          builder: (context, size) => Wrap(
            spacing: 12,
            runSpacing: 12,
            children: [
              SizedBox(
                width: size.maxWidth >= 700
                    ? (size.maxWidth - 24) / 3
                    : size.maxWidth,
                child: DropdownButtonFormField<String>(
                  key: ValueKey('tipo-$_revision'),
                  initialValue: _tipo,
                  isExpanded: true,
                  decoration: const InputDecoration(labelText: 'Tipo'),
                  items: [
                    const DropdownMenuItem(
                      value: null,
                      child: Text('Todos los tipos'),
                    ),
                    for (final t in opciones.tipos)
                      DropdownMenuItem(value: t, child: Text(t)),
                  ],
                  onChanged: _pendiente
                      ? null
                      : (v) => setState(() => _tipo = v),
                ),
              ),
              SizedBox(
                width: size.maxWidth >= 700
                    ? (size.maxWidth - 24) / 3
                    : size.maxWidth,
                child: DropdownButtonFormField<int>(
                  key: ValueKey('anio-$_revision'),
                  initialValue: _anio,
                  isExpanded: true,
                  decoration: const InputDecoration(labelText: 'Año'),
                  items: [
                    const DropdownMenuItem(
                      value: null,
                      child: Text('Todos los años'),
                    ),
                    for (final a in opciones.anios)
                      DropdownMenuItem(value: a, child: Text('$a')),
                  ],
                  onChanged: _pendiente
                      ? null
                      : (v) => setState(() => _anio = v),
                ),
              ),
              SizedBox(
                width: size.maxWidth >= 700
                    ? (size.maxWidth - 24) / 3
                    : size.maxWidth,
                child: DropdownButtonFormField<String>(
                  key: ValueKey('ugel-$_revision'),
                  initialValue: _ugel,
                  isExpanded: true,
                  decoration: const InputDecoration(labelText: 'UGEL'),
                  items: [
                    const DropdownMenuItem(
                      value: null,
                      child: Text('Todas las UGEL'),
                    ),
                    for (final u in opciones.ugels)
                      DropdownMenuItem(value: u, child: Text(u)),
                  ],
                  onChanged: _pendiente
                      ? null
                      : (v) => setState(() => _ugel = v),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),
        Wrap(
          spacing: 12,
          runSpacing: 12,
          children: [
            FilledButton.icon(
              onPressed: _pendiente ? null : _buscar,
              icon: const Icon(Icons.tune),
              label: const Text('Aplicar filtros'),
            ),
            TextButton(
              onPressed: _pendiente ? null : () => _buscar(limpiar: true),
              child: const Text('Limpiar filtros'),
            ),
          ],
        ),
      ],
    ),
  );
  Widget _tarjeta(Publicacion p) => Card(
    margin: EdgeInsets.zero,
    child: Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(
                Icons.description_outlined,
                color: WillakuyColors.steel,
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  p.tipo,
                  style: const TextStyle(
                    color: WillakuyColors.steel,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 18),
          Text(
            p.titulo,
            style: Theme.of(
              context,
            ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 12),
          Text('Publicado: ${fechaLegible(p.fecha)}'),
          if (p.ugel != null) Text(p.ugel!),
          const SizedBox(height: 20),
          OutlinedButton(
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute<void>(
                builder: (_) =>
                    PublicacionPage(repository: widget.repository, id: p.id),
              ),
            ),
            child: const Text('Ver publicación'),
          ),
        ],
      ),
    ),
  );
}

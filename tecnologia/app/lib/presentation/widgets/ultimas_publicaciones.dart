import 'package:flutter/material.dart';
import '../../domain/catalogo_repository.dart';
import '../formato.dart';
import 'async_result.dart';

class UltimasPublicaciones extends StatefulWidget {
  const UltimasPublicaciones({
    super.key,
    required this.repository,
    required this.onAbrir,
  });
  final CatalogoRepository repository;
  final ValueChanged<String> onAbrir;
  @override
  State<UltimasPublicaciones> createState() => _UltimasPublicacionesState();
}

class _UltimasPublicacionesState extends State<UltimasPublicaciones> {
  late Future<PaginaPublicaciones> _future;
  @override
  void initState() {
    super.initState();
    _cargar();
  }

  void _cargar() {
    _future = watchResult(
      Future.sync(() => widget.repository.listar(const FiltroCatalogo())),
    );
  }

  @override
  Widget build(BuildContext context) => AsyncResult<PaginaPublicaciones>(
    future: _future,
    onRetry: () => setState(_cargar),
    builder: (pagina) => pagina.items.isEmpty
        ? const EmptyResult(message: 'Aún no hay publicaciones para mostrar.')
        : Column(
            children: [
              for (final p in pagina.items.take(3))
                ListTile(
                  contentPadding: const EdgeInsets.symmetric(vertical: 12),
                  leading: const Icon(Icons.description_outlined),
                  title: Text(
                    p.titulo,
                    style: const TextStyle(fontWeight: FontWeight.w700),
                  ),
                  subtitle: Text('${p.tipo} · ${fechaLegible(p.fecha)}'),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => widget.onAbrir(p.id),
                ),
            ],
          ),
  );
}

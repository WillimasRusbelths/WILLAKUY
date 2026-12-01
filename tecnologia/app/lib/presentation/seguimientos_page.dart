import 'package:flutter/material.dart';
import '../domain/catalogo_repository.dart';
import 'publicacion_page.dart';
import 'seguimientos_controller.dart';
import 'theme.dart';

class EstadoSeguimientos extends StatelessWidget {
  const EstadoSeguimientos({super.key, required this.controller});
  final SeguimientosController controller;
  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      if (controller.ocupado)
        const LinearProgressIndicator(
          semanticsLabel: 'Actualizando seguimientos y avisos',
        ),
      if (controller.error case final error?)
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Semantics(liveRegion: true, child: Text(error)),
              TextButton.icon(
                onPressed: controller.ocupado ? null : controller.reintentar,
                icon: const Icon(Icons.refresh),
                label: const Text('Reintentar'),
              ),
            ],
          ),
        ),
    ],
  );
}

class SeguimientosPage extends StatelessWidget {
  const SeguimientosPage({
    super.key,
    required this.catalogo,
    this.avisos = false,
  });
  final CatalogoRepository catalogo;
  final bool avisos;
  @override
  Widget build(BuildContext context) {
    final c = SeguimientosScope.maybeOf(context);
    if (c == null) {
      return const Center(
        child: Text('El servicio de seguimientos no está configurado.'),
      );
    }
    void abrir(String id) => Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => PublicacionPage(repository: catalogo, id: id),
      ),
    );
    final p = c.paginaAvisos;
    return ListView(
      padding: const EdgeInsets.all(20),
      children: [
        Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 1000),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Wrap(
                  alignment: WrapAlignment.spaceBetween,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  spacing: 12,
                  runSpacing: 8,
                  children: [
                    Text(
                      avisos ? 'Avisos' : 'Mis seguimientos',
                      style: Theme.of(context).textTheme.headlineSmall
                          ?.copyWith(fontWeight: FontWeight.w700),
                    ),
                    OutlinedButton.icon(
                      onPressed: c.ocupado ? null : () => c.actualizar(),
                      icon: const Icon(Icons.refresh),
                      label: const Text('Actualizar'),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                Text(
                  avisos
                      ? 'Las novedades se consultan al abrir WILLAKUY o volver a la app.'
                      : 'Sigue documentos o convocatorias desde su ficha. Los seguimientos pertenecen a esta instalación.',
                ),
                EstadoSeguimientos(controller: c),
                if (!c.listo && !c.ocupado && c.error == null)
                  TextButton(
                    onPressed: () => c.actualizar(),
                    child: const Text('Cargar seguimientos'),
                  ),
                if (c.listo &&
                    (avisos
                        ? (p?.items.isEmpty ?? true)
                        : c.seguimientos.isEmpty))
                  Padding(
                    padding: const EdgeInsets.symmetric(vertical: 32),
                    child: Text(
                      avisos
                          ? 'No tienes avisos.'
                          : 'Todavía no sigues publicaciones. Abre Explorar para elegir una.',
                    ),
                  ),
                if (!avisos)
                  for (final s in c.seguimientos)
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(16),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              s.publicacion.titulo,
                              style: Theme.of(context).textTheme.titleMedium,
                            ),
                            const SizedBox(height: 8),
                            Text(s.alcance.etiqueta),
                            const SizedBox(height: 12),
                            Wrap(
                              spacing: 12,
                              runSpacing: 8,
                              children: [
                                OutlinedButton(
                                  onPressed: () => abrir(s.publicacion.id),
                                  child: const Text('Ver publicación'),
                                ),
                                TextButton(
                                  onPressed: c.ocupado
                                      ? null
                                      : () => c.cambiar(
                                          s.publicacion.id,
                                          s.alcance,
                                          false,
                                        ),
                                  child: const Text('Dejar de seguir'),
                                ),
                              ],
                            ),
                          ],
                        ),
                      ),
                    ),
                if (avisos && p != null) ...[
                  Padding(
                    padding: const EdgeInsets.symmetric(vertical: 16),
                    child: Text(
                      '${p.pendientes} ${p.pendientes == 1 ? 'pendiente' : 'pendientes'} · ${p.total} ${p.total == 1 ? 'aviso' : 'avisos'}',
                    ),
                  ),
                  for (final a in p.items)
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(16),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                Icon(
                                  a.pendiente
                                      ? Icons.mark_email_unread_outlined
                                      : Icons.drafts_outlined,
                                  color: WillakuyColors.navy,
                                ),
                                const SizedBox(width: 10),
                                Expanded(
                                  child: Text(
                                    '${a.etiqueta} · ${a.pendiente ? "Pendiente" : "Leído"}',
                                  ),
                                ),
                              ],
                            ),
                            const SizedBox(height: 12),
                            Text(
                              a.publicacion.titulo,
                              style: Theme.of(context).textTheme.titleMedium,
                            ),
                            const SizedBox(height: 12),
                            Wrap(
                              spacing: 12,
                              runSpacing: 8,
                              children: [
                                OutlinedButton(
                                  onPressed: () => abrir(a.publicacion.id),
                                  child: const Text('Ver publicación'),
                                ),
                                if (a.pendiente)
                                  TextButton(
                                    onPressed: c.ocupado
                                        ? null
                                        : () => c.leer(a),
                                    child: const Text('Marcar como leído'),
                                  ),
                              ],
                            ),
                          ],
                        ),
                      ),
                    ),
                  const SizedBox(height: 16),
                  Wrap(
                    spacing: 12,
                    runSpacing: 8,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      OutlinedButton(
                        onPressed: c.ocupado || p.pagina <= 1
                            ? null
                            : () => c.actualizar(pagina: p.pagina - 1),
                        child: const Text('Anterior'),
                      ),
                      Text('Página ${p.pagina}'),
                      OutlinedButton(
                        onPressed: c.ocupado || !p.tieneSiguiente
                            ? null
                            : () => c.actualizar(pagina: p.pagina + 1),
                        child: const Text('Siguiente'),
                      ),
                    ],
                  ),
                ],
              ],
            ),
          ),
        ),
      ],
    );
  }
}

import 'package:flutter/material.dart';

import '../../domain/respuesta_documental.dart';
import 'async_result.dart';
import 'pasaje_documental.dart';
import 'source_link.dart';
import '../theme.dart';

class RespuestaDocumentalView extends StatelessWidget {
  const RespuestaDocumentalView({
    super.key,
    required this.respuesta,
    this.mostrarFuentes = false,
    this.onPublicacion,
  });

  final RespuestaDocumental respuesta;
  final bool mostrarFuentes;
  final ValueChanged<FuenteRespuesta>? onPublicacion;

  @override
  Widget build(BuildContext context) {
    if (respuesta.estado == EstadoRespuestaDocumental.sinEvidencia) {
      return const EmptyResult(
        message: 'No hay evidencia suficiente para responder esta consulta.',
      );
    }
    if (mostrarFuentes) {
      return _PilotoRespuesta(
        respuesta: respuesta,
        onPublicacion: onPublicacion,
      );
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          'Respuesta con fuentes',
          style: Theme.of(context).textTheme.titleLarge?.copyWith(
            fontWeight: FontWeight.w700,
            color: WillakuyColors.navy,
          ),
        ),
        const SizedBox(height: 8),
        const Text(
          'Respuesta documental. Abre las citas para revisar su respaldo.',
        ),
        const SizedBox(height: 12),
        for (final afirmacion in respuesta.afirmaciones)
          Card(
            margin: const EdgeInsets.only(bottom: 16),
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  SelectableText(
                    afirmacion.texto,
                    style: Theme.of(
                      context,
                    ).textTheme.bodyLarge?.copyWith(height: 1.6),
                  ),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 8,
                    children: [
                      for (final id in afirmacion.citas)
                        _Cita(fuente: respuesta.fuentes[id]!),
                    ],
                  ),
                ],
              ),
            ),
          ),
        if (mostrarFuentes) ...[
          const SizedBox(height: 8),
          for (final fuente in respuesta.fuentes.values)
            _FuenteCard(fuente: fuente, onPublicacion: onPublicacion),
        ],
      ],
    );
  }
}

class EvidenciaDisponible extends StatelessWidget {
  const EvidenciaDisponible({
    super.key,
    required this.fuentes,
    this.mostrarPasajes = false,
    this.onPublicacion,
  });

  final Iterable<FuenteRespuesta> fuentes;
  final bool mostrarPasajes;
  final ValueChanged<FuenteRespuesta>? onPublicacion;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      const Text('Evidencia recuperada'),
      const SizedBox(height: 8),
      Wrap(
        spacing: 8,
        children: [for (final fuente in fuentes) _Cita(fuente: fuente)],
      ),
      if (mostrarPasajes) ...[
        const SizedBox(height: 16),
        for (final fuente in fuentes)
          _FuenteCard(fuente: fuente, onPublicacion: onPublicacion),
      ],
    ],
  );
}

class _PilotoRespuesta extends StatefulWidget {
  const _PilotoRespuesta({required this.respuesta, this.onPublicacion});
  final ValueChanged<FuenteRespuesta>? onPublicacion;
  final RespuestaDocumental respuesta;
  @override
  State<_PilotoRespuesta> createState() => _PilotoRespuestaState();
}

class _PilotoRespuestaState extends State<_PilotoRespuesta> {
  final _fuentes = <String, GlobalKey>{};
  String? _seleccionada;

  Future<void> _seleccionar(String id) async {
    setState(() => _seleccionada = id);
    final target = _fuentes[id]?.currentContext;
    if (target != null) {
      await Scrollable.ensureVisible(
        target,
        alignment: .25,
        duration: MediaQuery.disableAnimationsOf(context)
            ? Duration.zero
            : const Duration(milliseconds: 180),
      );
    }
  }

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Text(
        'Respuesta con fuente',
        style: Theme.of(context).textTheme.titleLarge?.copyWith(
          color: WillakuyColors.navy,
          fontWeight: FontWeight.w700,
        ),
      ),
      const SizedBox(height: 18),
      for (final afirmacion in widget.respuesta.afirmaciones) ...[
        SelectionArea(
          child: Text.rich(
            TextSpan(
              children: [
                TextSpan(text: '${afirmacion.texto} '),
                for (final id in afirmacion.citas)
                  WidgetSpan(
                    alignment: PlaceholderAlignment.middle,
                    child: Tooltip(
                      message: 'Ver cita $id',
                      child: TextButton(
                        style: TextButton.styleFrom(
                          backgroundColor: WillakuyColors.pale,
                          foregroundColor: WillakuyColors.steel,
                          minimumSize: const Size(32, 32),
                          padding: const EdgeInsets.symmetric(horizontal: 6),
                          tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(6),
                          ),
                        ),
                        onPressed: () => _seleccionar(id),
                        child: Text('[${id.substring(1)}]'),
                      ),
                    ),
                  ),
              ],
            ),
            style: Theme.of(context).textTheme.bodyLarge?.copyWith(
              fontSize: 18,
              height: 1.6,
              letterSpacing: 0,
            ),
          ),
        ),
        const SizedBox(height: 8),
      ],
      const ExcludeSemantics(
        child: SizedBox(
          height: 30,
          child: CustomPaint(painter: _ConexionCita()),
        ),
      ),
      for (final fuente in widget.respuesta.fuentes.values)
        _FuenteCard(
          key: _fuentes.putIfAbsent(fuente.citaId, GlobalKey.new),
          fuente: fuente,
          seleccionada: _seleccionada == fuente.citaId,
          onPublicacion: widget.onPublicacion,
        ),
    ],
  );
}

class _ConexionCita extends CustomPainter {
  const _ConexionCita();
  @override
  void paint(Canvas canvas, Size size) {
    final start = size.width - 40;
    final path = Path()
      ..moveTo(start, 0)
      ..lineTo(start, 8)
      ..quadraticBezierTo(start, 18, start - 12, 18)
      ..lineTo(16, 18)
      ..quadraticBezierTo(10, 18, 10, 26)
      ..lineTo(10, 30);
    final paint = Paint()
      ..color = WillakuyColors.steel
      ..strokeWidth = 1
      ..style = PaintingStyle.stroke;
    canvas.drawPath(path, paint);
    canvas.drawCircle(
      const Offset(10, 30),
      2.5,
      Paint()..color = WillakuyColors.steel,
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

class _FuenteCard extends StatelessWidget {
  const _FuenteCard({
    super.key,
    required this.fuente,
    this.seleccionada = false,
    this.onPublicacion,
  });
  final FuenteRespuesta fuente;
  final bool seleccionada;
  final ValueChanged<FuenteRespuesta>? onPublicacion;

  @override
  Widget build(BuildContext context) => AnimatedContainer(
    duration: MediaQuery.disableAnimationsOf(context)
        ? Duration.zero
        : const Duration(milliseconds: 180),
    margin: const EdgeInsets.only(bottom: 16),
    padding: const EdgeInsets.all(16),
    decoration: BoxDecoration(
      color: WillakuyColors.pale,
      borderRadius: BorderRadius.circular(14),
      border: Border.all(
        color: seleccionada ? WillakuyColors.steel : WillakuyColors.line,
        width: seleccionada ? 2 : 1,
      ),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Icon(
              Icons.description_outlined,
              color: WillakuyColors.navy,
              size: 24,
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    fuente.titulo,
                    style: Theme.of(context).textTheme.titleSmall?.copyWith(
                      color: WillakuyColors.navy,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    'Página ${fuente.pagina}',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
              ),
            ),
            const SizedBox(width: 4),
            SourceLink(uri: fuente.fuente, label: 'Abrir PDF', showUrl: false),
          ],
        ),
        if (onPublicacion != null)
          TextButton.icon(
            onPressed: () => onPublicacion!(fuente),
            icon: const Icon(Icons.library_books_outlined),
            label: const Text('Ver publicación'),
          ),
        const Divider(height: 24),
        SelectableText(
          '“${fuente.texto}”',
          style: Theme.of(context).textTheme.bodyMedium?.copyWith(
            height: 1.6,
            fontSize: 16,
            letterSpacing: 0,
            fontStyle: FontStyle.italic,
          ),
        ),
      ],
    ),
  );
}

class _Cita extends StatelessWidget {
  const _Cita({required this.fuente});

  final FuenteRespuesta fuente;

  @override
  Widget build(BuildContext context) => OutlinedButton(
    onPressed: () => showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        scrollable: true,
        title: Text('Cita ${fuente.citaId}'),
        content: PasajeDocumental(
          titulo: fuente.titulo,
          pagina: fuente.pagina,
          texto: fuente.texto,
          fuente: fuente.fuente,
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Cerrar'),
          ),
        ],
      ),
    ),
    child: Text('Ver cita ${fuente.citaId}'),
  );
}

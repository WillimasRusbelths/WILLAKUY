import 'package:flutter/material.dart';
import '../../domain/catalogo_repository.dart';
import '../../domain/seguimientos_repository.dart';
import '../seguimientos_controller.dart';
import '../seguimientos_page.dart';

class SeguirPublicacion extends StatelessWidget {
  const SeguirPublicacion({super.key, required this.publicacion});
  final Publicacion publicacion;
  @override
  Widget build(BuildContext context) {
    final c = SeguimientosScope.maybeOf(context);
    if (c == null) return const SizedBox.shrink();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const SizedBox(height: 16),
        const Text(
          'Recibe avisos dentro de WILLAKUY sobre actualizaciones verificadas.',
        ),
        EstadoSeguimientos(controller: c),
        if (c.listo)
          for (final alcance in AlcanceSeguimiento.values)
            SwitchListTile.adaptive(
              contentPadding: EdgeInsets.zero,
              title: Text(alcance.etiqueta),
              subtitle: Text(
                alcance == AlcanceSeguimiento.documento
                    ? 'Nuevas versiones de este documento.'
                    : 'Nuevas versiones y publicaciones relacionadas.',
              ),
              value: c.sigue(publicacion.id, alcance),
              onChanged: c.ocupado
                  ? null
                  : (v) => c.cambiar(publicacion.id, alcance, v),
            ),
        if (!c.listo && !c.ocupado && c.error == null)
          TextButton(
            onPressed: () => c.actualizar(),
            child: const Text('Cargar seguimientos'),
          ),
      ],
    );
  }
}

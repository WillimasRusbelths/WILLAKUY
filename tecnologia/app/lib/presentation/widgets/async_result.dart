import 'package:flutter/material.dart';

import '../../domain/consulta_repository.dart';

// Observa errores inmediatos antes del siguiente frame. El Future original
// conserva su resultado/error para que FutureBuilder lo muestre y permita reintentar.
Future<T> watchResult<T>(Future<T> future) {
  future.ignore();
  return future;
}

class AsyncResult<T> extends StatelessWidget {
  const AsyncResult({
    super.key,
    required this.future,
    required this.onRetry,
    required this.builder,
    this.errorDetails,
  });

  final Future<T> future;
  final VoidCallback onRetry;
  final Widget Function(T data) builder;
  final Widget? Function(Object error)? errorDetails;

  @override
  Widget build(BuildContext context) => FutureBuilder<T>(
    future: future,
    builder: (context, snapshot) {
      if (snapshot.connectionState != ConnectionState.done) {
        return const Padding(
          padding: EdgeInsets.all(40),
          child: Center(
            child: CircularProgressIndicator(semanticsLabel: 'Cargando'),
          ),
        );
      }
      if (snapshot.hasError) {
        final error = snapshot.error!;
        final detalles = errorDetails?.call(error);
        return Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.cloud_off_outlined, size: 36),
              const SizedBox(height: 12),
              Text(
                error is ConsultaFailure
                    ? error.mensaje
                    : 'No se pudo completar la consulta. Puedes reintentar.',
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 16),
              FilledButton.icon(
                onPressed: onRetry,
                icon: const Icon(Icons.refresh),
                label: const Text('Reintentar'),
              ),
              if (detalles != null) ...[const SizedBox(height: 16), detalles],
            ],
          ),
        );
      }
      return builder(snapshot.data as T);
    },
  );
}

class EmptyResult extends StatelessWidget {
  const EmptyResult({super.key, required this.message});
  final String message;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 40, horizontal: 16),
    child: Column(
      children: [
        Icon(
          Icons.search_off_outlined,
          size: 40,
          color: Theme.of(context).colorScheme.onSurfaceVariant,
        ),
        const SizedBox(height: 12),
        Text(message, textAlign: TextAlign.center),
      ],
    ),
  );
}

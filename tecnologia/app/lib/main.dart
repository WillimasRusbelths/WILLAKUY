import 'package:flutter/material.dart';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import 'app.dart';
import 'data/admin_factory.dart';
import 'data/seguimientos_factory.dart';
import 'core/app_config.dart';
import 'data/http_consulta_repository.dart';
import 'data/http_catalogo_repository.dart';

void main() {
  configurarRutasWeb();
  const baseUrl = String.fromEnvironment('API_BASE_URL');
  AppConfig config;
  try {
    config = AppConfig(
      baseUrl,
      requireHttps:
          kReleaseMode &&
          !kIsWeb &&
          defaultTargetPlatform == TargetPlatform.android,
    );
  } on ArgumentError {
    runApp(
      const MaterialApp(
        home: Scaffold(
          body: Center(
            child: Padding(
              padding: EdgeInsets.all(24),
              child: Text(
                'Falta configurar una dirección válida para el servicio.',
              ),
            ),
          ),
        ),
      ),
    );
    return;
  }
  final client = http.Client();
  runApp(
    WillakuyApp(
      administracion: crearAdministracion(),
      googleClientId: const String.fromEnvironment('ADMIN_GOOGLE_CLIENT_ID'),
      seguimientos: crearSeguimientos(config),
      repository: HttpConsultaRepository(config: config, client: client),
      catalogo: HttpCatalogoRepository(config: config, client: client),
    ),
  );
}

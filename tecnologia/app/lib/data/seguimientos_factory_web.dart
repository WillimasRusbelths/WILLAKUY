import 'package:http/browser_client.dart';
import '../core/app_config.dart';
import 'http_seguimientos_repository.dart';

/// Siempre mismo origen: la cookie HttpOnly no se copia a Dart ni a localStorage.
HttpSeguimientosRepository crearSeguimientos(AppConfig config) =>
    HttpSeguimientosRepository(
      config: AppConfig(Uri.base.origin),
      client: BrowserClient(),
      cookie: true,
    );

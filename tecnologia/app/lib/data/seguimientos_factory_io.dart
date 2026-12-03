import 'package:http/http.dart' as http;
import '../core/app_config.dart';
import 'credencial_store.dart';
import 'http_seguimientos_repository.dart';

HttpSeguimientosRepository crearSeguimientos(AppConfig config) =>
    HttpSeguimientosRepository(
      config: config,
      client: http.Client(),
      cookie: false,
      store: AndroidCredencialStore(config.apiBaseUrl.origin),
    );

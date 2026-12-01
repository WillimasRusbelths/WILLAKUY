import 'package:http/browser_client.dart';
import 'package:flutter_web_plugins/url_strategy.dart';

import 'http_admin_repository.dart';

HttpAdminRepository crearAdministracion() => HttpAdminRepository(
  origin: Uri.parse(Uri.base.origin),
  client: BrowserClient()..withCredentials = true,
);

void configurarRutasWeb() => usePathUrlStrategy();

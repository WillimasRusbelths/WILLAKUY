class AppConfig {
  AppConfig(String value, {bool requireHttps = false})
    : apiBaseUrl = _parse(value, requireHttps: requireHttps);

  final Uri apiBaseUrl;

  static Uri _parse(String value, {required bool requireHttps}) {
    final uri = Uri.tryParse(value.trim());
    if (uri == null ||
        !uri.hasAuthority ||
        uri.host.isEmpty ||
        (requireHttps && uri.scheme != 'https') ||
        !{'http', 'https'}.contains(uri.scheme) ||
        uri.userInfo.isNotEmpty ||
        uri.hasQuery ||
        uri.hasFragment ||
        !{'', '/'}.contains(uri.path)) {
      throw ArgumentError('API_BASE_URL debe ser un origen HTTP(S) válido.');
    }
    return uri;
  }
}

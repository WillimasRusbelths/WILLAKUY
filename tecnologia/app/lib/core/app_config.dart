class AppConfig {
  AppConfig(String value) : apiBaseUrl = _parse(value);

  final Uri apiBaseUrl;

  static Uri _parse(String value) {
    final uri = Uri.tryParse(value.trim());
    if (uri == null ||
        !uri.hasAuthority ||
        uri.host.isEmpty ||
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

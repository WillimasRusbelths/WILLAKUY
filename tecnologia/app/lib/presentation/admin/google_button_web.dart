// ignore_for_file: non_constant_identifier_names
// Los nombres de las propiedades pertenecen a la API externa de Google.
import 'dart:async';
import 'dart:js_interop';
import 'dart:ui_web' as ui_web;
import 'package:flutter/material.dart';
import 'package:web/web.dart' as web;

@JS('google.accounts.id')
external _Google get _google;
extension type _Google(JSObject _) implements JSObject {
  external void initialize(_Configuration config);
  external void renderButton(web.HTMLElement parent, _Options options);
}
extension type _Configuration._(JSObject _) implements JSObject {
  external factory _Configuration({
    required String client_id,
    required String nonce,
    required JSFunction callback,
    required bool auto_select,
    required String ux_mode,
  });
}
extension type _Options._(JSObject _) implements JSObject {
  external factory _Options({
    required String type,
    required String theme,
    required String size,
    required String text,
    required String shape,
    required String locale,
    required int width,
  });
}
extension type _Credential(JSObject _) implements JSObject {
  external String? get credential;
}

Future<void>? _sdk;
Future<void> _loadSdk() => _sdk ??= (() async {
  final loaded = Completer<void>();
  final script = web.HTMLScriptElement()
    ..src = 'https://accounts.google.com/gsi/client?hl=es'
    ..async = true;
  script.addEventListener(
    'load',
    ((web.Event _) {
      if (!loaded.isCompleted) loaded.complete();
    }).toJS,
  );
  script.addEventListener(
    'error',
    ((web.Event _) {
      if (!loaded.isCompleted) {
        loaded.completeError(StateError('google_no_disponible'));
      }
    }).toJS,
  );
  web.document.head!.appendChild(script);
  try {
    await loaded.future.timeout(const Duration(seconds: 15));
  } catch (_) {
    script.remove();
    _sdk = null;
    rethrow;
  }
})();

typedef GoogleButtonBuilder =
    Widget Function({
      required String clientId,
      required String nonce,
      required ValueChanged<String> onCredential,
      required VoidCallback onError,
    });

Widget googleIdentityButton({
  required String clientId,
  required String nonce,
  required ValueChanged<String> onCredential,
  required VoidCallback onError,
}) => _GoogleButton(
  clientId: clientId,
  nonce: nonce,
  onCredential: onCredential,
  onError: onError,
);

class _GoogleButton extends StatefulWidget {
  const _GoogleButton({
    required this.clientId,
    required this.nonce,
    required this.onCredential,
    required this.onError,
  });
  final String clientId, nonce;
  final ValueChanged<String> onCredential;
  final VoidCallback onError;
  @override
  State<_GoogleButton> createState() => _GoogleButtonState();
}

class _GoogleButtonState extends State<_GoogleButton> {
  static int _counter = 0;
  late final String _viewType;
  late final web.HTMLDivElement _element;
  bool _received = false;
  int _width = 200;
  @override
  void initState() {
    super.initState();
    _viewType = 'willakuy-google-${_counter++}';
    _element = web.HTMLDivElement()
      ..style.width = '100%'
      ..style.height = '48px';
    ui_web.platformViewRegistry.registerViewFactory(_viewType, (_) => _element);
  }

  Future<void> _render() async {
    try {
      await _loadSdk();
      if (!mounted) return;
      // Renovar nonce por desafío; nunca abrir One Tap ni seleccionar cuenta automáticamente.
      _google.initialize(
        _Configuration(
          client_id: widget.clientId,
          nonce: widget.nonce,
          auto_select: false,
          ux_mode: 'popup',
          callback: ((JSObject response) {
            if (!mounted || _received) return;
            final value = _Credential(response).credential;
            if (value == null || value.isEmpty || value.length > 8192) {
              widget.onError();
              return;
            }
            _received = true;
            widget.onCredential(value);
          }).toJS,
        ),
      );
      _google.renderButton(
        _element,
        _Options(
          type: 'standard',
          theme: 'outline',
          size: 'large',
          text: 'continue_with',
          shape: 'pill',
          locale: 'es',
          width: _width,
        ),
      );
    } catch (_) {
      if (mounted) widget.onError();
    }
  }

  @override
  void dispose() {
    _received = true;
    _element.remove();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, size) {
      _width = size.maxWidth.clamp(200, 280).toInt();
      return SizedBox(
        height: 48,
        width: _width.toDouble(),
        child: HtmlElementView(
          viewType: _viewType,
          onPlatformViewCreated: (_) => _render(),
        ),
      );
    },
  );
}

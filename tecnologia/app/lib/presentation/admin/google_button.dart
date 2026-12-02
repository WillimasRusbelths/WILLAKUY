import 'package:flutter/widgets.dart';

export 'google_button_stub.dart'
    if (dart.library.js_interop) 'google_button_web.dart';

typedef AdminGoogleButtonBuilder =
    Widget Function({
      required String clientId,
      required String nonce,
      required ValueChanged<String> onCredential,
      required VoidCallback onError,
    });

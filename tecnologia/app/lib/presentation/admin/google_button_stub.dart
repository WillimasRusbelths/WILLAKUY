import 'package:flutter/material.dart';

Widget googleIdentityButton({
  required String clientId,
  required String nonce,
  required ValueChanged<String> onCredential,
  required VoidCallback onError,
}) => const Text('El acceso del personal está disponible desde la web.');

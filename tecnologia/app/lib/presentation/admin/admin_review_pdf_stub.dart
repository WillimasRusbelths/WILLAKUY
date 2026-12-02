import 'dart:typed_data';

import 'package:flutter/material.dart';

class AdminReviewPdf extends StatelessWidget {
  const AdminReviewPdf({super.key, required this.bytes, required this.page});
  final Uint8List bytes;
  final int page;
  @override
  Widget build(BuildContext context) =>
      const Text('El visor PDF está disponible en la web.');
}

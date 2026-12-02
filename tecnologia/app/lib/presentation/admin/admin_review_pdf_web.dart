import 'dart:js_interop';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:web/web.dart' as web;

class AdminReviewPdf extends StatefulWidget {
  const AdminReviewPdf({super.key, required this.bytes, required this.page});
  final Uint8List bytes;
  final int page;

  @override
  State<AdminReviewPdf> createState() => _AdminReviewPdfState();
}

class _AdminReviewPdfState extends State<AdminReviewPdf> {
  late final String _url;
  web.HTMLIFrameElement? _frame;
  String get _pageUrl => '$_url#page=${widget.page}';

  @override
  void initState() {
    super.initState();
    _url = web.URL.createObjectURL(web.Blob(
      [widget.bytes.toJS].toJS,
      web.BlobPropertyBag(type: 'application/pdf'),
    ));
  }

  @override
  void didUpdateWidget(AdminReviewPdf oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.page != widget.page) _frame?.src = _pageUrl;
  }

  @override
  void dispose() {
    _frame?.src = 'about:blank';
    web.URL.revokeObjectURL(_url);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      TextButton.icon(
        onPressed: () {
          final link = web.HTMLAnchorElement()
            ..href = _pageUrl
            ..target = '_blank'
            ..rel = 'noopener noreferrer';
          link.click();
        },
        icon: const Icon(Icons.open_in_new),
        label: const Text('Abrir PDF en otra pestaña'),
      ),
      SizedBox(height: 520, child: HtmlElementView.fromTagName(
        tagName: 'iframe',
        onElementCreated: (element) {
          if (!mounted) return;
          final frame = _frame = element as web.HTMLIFrameElement;
          frame
            ..title = 'PDF original de la versión seleccionada'
            ..referrerPolicy = 'no-referrer'
            ..src = _pageUrl;
          frame.style.border = '0';
        },
      )),
    ],
  );
}

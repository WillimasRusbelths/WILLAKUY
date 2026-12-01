import 'dart:async';
import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter/semantics.dart';

/// El gesto abre autenticación; no representa una comprobación de permisos.
class AdminBrandAccess extends StatefulWidget {
  const AdminBrandAccess({
    super.key,
    required this.child,
    required this.onOpen,
    this.onTap,
    this.focusNode,
  });
  final Widget child;
  final VoidCallback onOpen;
  final VoidCallback? onTap;
  final FocusNode? focusNode;
  @override
  State<AdminBrandAccess> createState() => _AdminBrandAccessState();
}

class _AdminBrandAccessState extends State<AdminBrandAccess> {
  Timer? _timer;
  int? _pointer;
  Offset? _start;
  bool _opened = false;
  void _cancel() {
    _timer?.cancel();
    _timer = null;
    _pointer = null;
  }

  void _open() {
    if (_opened) return;
    _opened = true;
    _timer?.cancel();
    widget.onOpen();
  }

  @override
  void dispose() {
    _cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => FocusableActionDetector(
    focusNode: widget.focusNode,
    shortcuts: const {
      SingleActivator(LogicalKeyboardKey.enter): ActivateIntent(),
      SingleActivator(LogicalKeyboardKey.space): ActivateIntent(),
    },
    actions: {
      ActivateIntent: CallbackAction<ActivateIntent>(
        onInvoke: (_) {
          _opened = false;
          _open();
          return null;
        },
      ),
    },
    child: Semantics(
      identifier: 'willakuy-admin-logo',
      container: true,
      button: true,
      label: 'WILLAKUY. Acceso del personal con Enter.',
      customSemanticsActions: {
        const CustomSemanticsAction(label: 'Acceso del personal'): () {
          _opened = false;
          _open();
        },
      },
      excludeSemantics: true,
      child: Listener(
        behavior: HitTestBehavior.opaque,
        onPointerDown: (event) {
          if (_pointer != null) {
            _cancel();
            return;
          }
          if (event.buttons != kPrimaryButton) return;
          _opened = false;
          _pointer = event.pointer;
          _start = event.position;
          _timer = Timer(const Duration(seconds: 2), _open);
        },
        onPointerMove: (event) {
          if (_pointer == event.pointer &&
              _start != null &&
              (event.position - _start!).distance > 8) {
            _cancel();
          }
        },
        onPointerCancel: (_) => _cancel(),
        onPointerUp: (event) {
          final tap = event.pointer == _pointer && !_opened;
          _cancel();
          if (tap) widget.onTap?.call();
        },
        child: widget.child,
      ),
    ),
  );
}

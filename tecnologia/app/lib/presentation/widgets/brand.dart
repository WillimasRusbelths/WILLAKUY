import 'package:flutter/material.dart';
import '../theme.dart';

class WillakuyBrand extends StatelessWidget {
  const WillakuyBrand({super.key, this.compact = false});
  final bool compact;

  @override
  Widget build(BuildContext context) => Semantics(
    label: 'WILLAKUY',
    excludeSemantics: true,
    child: Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        SizedBox(
          width: compact ? 28 : 34,
          height: compact ? 32 : 38,
          child: const CustomPaint(painter: _Mark()),
        ),
        const SizedBox(width: 12),
        Text(
          'WILLAKUY',
          style: Theme.of(context).textTheme.titleLarge?.copyWith(
            fontWeight: FontWeight.w700,
            fontSize: compact ? 20 : 24,
            letterSpacing: .5,
            color: WillakuyColors.navy,
          ),
        ),
      ],
    ),
  );
}

class _Mark extends CustomPainter {
  const _Mark();

  @override
  void paint(Canvas canvas, Size size) {
    final left = Path()
      ..moveTo(0, size.height * .8)
      ..lineTo(size.width * .23, 0)
      ..lineTo(size.width * .55, size.height * .18)
      ..lineTo(size.width * .43, size.height)
      ..close();
    final right = Path()
      ..moveTo(size.width * .43, size.height)
      ..lineTo(size.width * .55, size.height * .18)
      ..lineTo(size.width, 0)
      ..lineTo(size.width * .85, size.height * .8)
      ..close();
    canvas.drawPath(left, Paint()..color = WillakuyColors.navy);
    canvas.drawPath(right, Paint()..color = WillakuyColors.steel);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

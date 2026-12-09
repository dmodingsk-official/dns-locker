import 'dart:math';
import 'package:flutter/material.dart';

class _Snowflake {
  final double x;
  final double speed;
  final double radius;
  final double drift;

  const _Snowflake(this.x, this.speed, this.radius, this.drift);
}

class SnowOverlay extends StatefulWidget {
  final bool enabled;
  final Widget child;

  const SnowOverlay({
    super.key,
    required this.enabled,
    required this.child,
  });

  @override
  State<SnowOverlay> createState() => _SnowOverlayState();
}

class _SnowOverlayState extends State<SnowOverlay> with SingleTickerProviderStateMixin {
  late final AnimationController _controller;
  late final List<_Snowflake> _flakes;

  @override
  void initState() {
    super.initState();
    final rng = Random(42);
    _flakes = List.generate(
      48,
      (_) => _Snowflake(
        rng.nextDouble(),
        0.35 + rng.nextDouble() * 0.65,
        1.5 + rng.nextDouble() * 2.5,
        rng.nextDouble() * pi * 2,
      ),
    );
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 7),
    );
    if (widget.enabled) {
      _controller.repeat();
    }
  }

  @override
  void didUpdateWidget(covariant SnowOverlay oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.enabled && !_controller.isAnimating) {
      _controller.repeat();
    } else if (!widget.enabled && _controller.isAnimating) {
      _controller.stop();
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (!widget.enabled) return widget.child;

    return Stack(
      children: [
        widget.child,
        Positioned.fill(
          child: IgnorePointer(
            child: AnimatedBuilder(
              animation: _controller,
              builder: (_, __) => CustomPaint(
                painter: _SnowPainter(_controller.value, _flakes),
              ),
            ),
          ),
        ),
      ],
    );
  }
}

class _SnowPainter extends CustomPainter {
  final double progress;
  final List<_Snowflake> flakes;

  _SnowPainter(this.progress, this.flakes);

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()..color = Colors.white.withValues(alpha: 0.75);
    for (final f in flakes) {
      final dy = ((progress * f.speed + f.x) % 1.0) * size.height;
      final dx = ((f.x + sin(progress * 2 * pi + f.drift) * 0.03) % 1.0) * size.width;
      canvas.drawCircle(Offset(dx, dy), f.radius, paint);
    }
  }

  @override
  bool shouldRepaint(covariant _SnowPainter oldDelegate) => oldDelegate.progress != progress;
}

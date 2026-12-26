import 'dart:math' as math;

import 'package:flutter/material.dart';

/// Deep water: dark at every hour, so the picture of the pond and an alarm are what stands out.
const deep = Color(0xFF06161A), surface = Color(0xFF0E252B), raised = Color(0xFF17353D);
const aqua = Color(0xFF62DCCB), foam = Color(0xFFEAF6F5), mist = Color(0xFF9DB8BB);
const urgentRed = Color(0xFFC4291C), coral = Color(0xFFFF8A78), amber = Color(0xFFF5B14C);

ThemeData pondTheme() {
  final scheme = ColorScheme.fromSeed(seedColor: const Color(0xFF0C5563), brightness: Brightness.dark).copyWith(
    surface: deep,
    onSurface: foam,
    onSurfaceVariant: mist,
    surfaceContainer: surface,
    surfaceContainerHigh: raised,
    surfaceContainerHighest: raised,
    primary: aqua,
    onPrimary: deep,
    secondaryContainer: raised,
    onSecondaryContainer: aqua,
    error: coral,
    onError: deep,
  );
  final corners = RoundedRectangleBorder(borderRadius: BorderRadius.circular(12));
  return ThemeData(
    colorScheme: scheme,
    scaffoldBackgroundColor: deep,
    appBarTheme: const AppBarTheme(backgroundColor: deep, scrolledUnderElevation: 0, centerTitle: false),
    navigationBarTheme: NavigationBarThemeData(
      height: 64,
      backgroundColor: deep,
      indicatorColor: raised,
      iconTheme: WidgetStateProperty.resolveWith(
        (on) => IconThemeData(color: on.contains(WidgetState.selected) ? aqua : mist),
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        minimumSize: const Size(64, 48),
        shape: corners,
        textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        minimumSize: const Size(64, 48),
        shape: corners,
        side: const BorderSide(color: raised),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: surface,
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide.none),
    ),
    snackBarTheme: const SnackBarThemeData(
      behavior: SnackBarBehavior.floating,
      backgroundColor: raised,
      contentTextStyle: TextStyle(color: foam, fontSize: 14),
    ),
  );
}

const headline = TextStyle(fontSize: 32, height: 1.15, fontWeight: FontWeight.w700, letterSpacing: -0.6);
const section = TextStyle(fontSize: 20, height: 1.4, fontWeight: FontWeight.w600);
const tabular = [FontFeature.tabularFigures()];

/// Rings spreading over water. Stands still when the phone is set to reduce motion.
class Ripples extends StatefulWidget {
  const Ripples({super.key, this.color = aqua, this.seconds = 6, this.center = Alignment.center});
  final Color color;
  final int seconds;
  final Alignment center;

  @override
  State<Ripples> createState() => _RipplesState();
}

class _RipplesState extends State<Ripples> with SingleTickerProviderStateMixin {
  late final _time = AnimationController(
    vsync: this,
    duration: Duration(seconds: widget.seconds),
  );

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (MediaQuery.disableAnimationsOf(context)) {
      _time
        ..stop()
        ..value = 0.4;
    } else if (!_time.isAnimating) {
      _time.repeat();
    }
  }

  @override
  void dispose() {
    _time.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => RepaintBoundary(
    child: CustomPaint(painter: _Rings(_time, widget.color, widget.center), size: Size.infinite),
  );
}

class _Rings extends CustomPainter {
  _Rings(this.time, this.color, this.center) : super(repaint: time);
  final Animation<double> time;
  final Color color;
  final Alignment center;

  @override
  void paint(Canvas canvas, Size size) {
    canvas.clipRect(Offset.zero & size);
    final at = center.alongSize(size), reach = size.longestSide * 0.75;
    for (var i = 0; i < 5; i++) {
      final far = (time.value + i / 5) % 1;
      final paint = Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1 + 5 * (1 - far)
        ..color = color.withValues(alpha: 0.5 * math.pow(1 - far, 1.6) * math.min(1, far * 8));
      canvas.drawOval(Rect.fromCenter(center: at, width: 2 * reach * far, height: 1.15 * reach * far), paint);
    }
  }

  @override
  bool shouldRepaint(_Rings old) => old.color != color || old.center != center;
}

/// The fish from the app icon.
class Fish extends StatelessWidget {
  const Fish({super.key, this.size = 120});
  final double size;

  @override
  Widget build(BuildContext context) => CustomPaint(size: Size(size, size * 0.42), painter: const _FishShape());
}

class _FishShape extends CustomPainter {
  const _FishShape();

  @override
  void paint(Canvas canvas, Size size) {
    final w = size.width, h = size.height, white = Paint()..color = foam;
    canvas.drawOval(Rect.fromLTWH(0, 0, w * 0.76, h), white);
    canvas.drawPath(
      Path()
        ..moveTo(w * 0.7, h * 0.5)
        ..lineTo(w, 0)
        ..lineTo(w * 0.93, h * 0.5)
        ..lineTo(w, h)
        ..close(),
      white,
    );
    canvas.drawCircle(Offset(w * 0.19, h * 0.39), w * 0.036, Paint()..color = const Color(0xFF0C5563));
  }

  @override
  bool shouldRepaint(_FishShape old) => false;
}

/// Water with the fish: where there is no picture of the real pond.
class PondHero extends StatelessWidget {
  const PondHero({super.key, this.lost = false});
  final bool lost;

  @override
  Widget build(BuildContext context) => Stack(
    fit: StackFit.expand,
    children: [
      const DecoratedBox(
        decoration: BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: [Color(0xFF0F5562), deep],
          ),
        ),
      ),
      Ripples(color: lost ? coral : aqua, center: const Alignment(0, 0.15)),
      Align(
        alignment: const Alignment(0, 0.15),
        child: lost ? const Icon(Icons.wifi_off, size: 72, color: foam) : const Fish(),
      ),
    ],
  );
}

/// A picture of an event or a video at the left of a row.
class Preview extends StatelessWidget {
  const Preview({super.key, required this.url, required this.headers, required this.icon});
  final Uri? url;
  final Map<String, String> headers;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    final nothing = ColoredBox(
      color: raised,
      child: Icon(icon, color: mist),
    );
    return ClipRRect(
      borderRadius: BorderRadius.circular(8),
      child: SizedBox(
        width: 96,
        height: 60,
        child: url == null
            ? nothing
            : Image.network(
                '$url',
                headers: headers,
                fit: BoxFit.cover,
                cacheWidth: 288,
                errorBuilder: (_, _, _) => nothing,
              ),
      ),
    );
  }
}

class PageTitle extends StatelessWidget {
  const PageTitle(this.text, {super.key});
  final String text;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 12),
    child: Text(text, style: headline),
  );
}

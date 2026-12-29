import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../text.dart';
import '../theme.dart';

/// One value per hour. Touch the line to read an hour.
class DayLine extends StatefulWidget {
  const DayLine({required this.values, required this.unit, required this.now, super.key});
  final List<double> values;
  final String unit;
  final DateTime now;
  @override
  State<DayLine> createState() => _DayLineState();
}

class _DayLineState extends State<DayLine> {
  int? _at;

  @override
  Widget build(BuildContext context) {
    final c = context.c, values = widget.values;
    final low = values.reduce(math.min), high = values.reduce(math.max);
    final i = _at ?? values.length - 1;
    final time = widget.now.subtract(Duration(hours: values.length - 1 - i));
    void touch(double x, double width) => setState(() => _at = (x / width * (values.length - 1)).round().clamp(0, values.length - 1));
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('${number(values[i])} ${widget.unit}', style: context.type.headlineSmall!.copyWith(fontFeatures: tabular)),
        Text(_at == null ? t('Bây giờ', 'Now') : t('Lúc ${clock(time)}', 'At ${clock(time)}'), style: context.type.bodyMedium!.copyWith(color: c.ink3)),
        const SizedBox(height: Gap.m),
        LayoutBuilder(
          builder: (context, box) => GestureDetector(
            behavior: HitTestBehavior.opaque,
            onTapDown: (e) => touch(e.localPosition.dx, box.maxWidth),
            onHorizontalDragUpdate: (e) => touch(e.localPosition.dx, box.maxWidth),
            onHorizontalDragEnd: (_) => setState(() => _at = null),
            child: SizedBox(height: 128, width: double.infinity, child: CustomPaint(painter: _LinePainter(values, i, _at != null, c))),
          ),
        ),
        const SizedBox(height: Gap.s),
        Text(
          t('Thấp nhất ${number(low)}, cao nhất ${number(high)} ${widget.unit}', 'Lowest ${number(low)}, highest ${number(high)} ${widget.unit}'),
          style: context.type.bodySmall!.copyWith(fontFeatures: tabular),
        ),
      ],
    );
  }
}

class _LinePainter extends CustomPainter {
  _LinePainter(this.values, this.at, this.touched, this.c);
  final List<double> values;
  final int at;
  final bool touched;
  final Look c;

  @override
  void paint(Canvas canvas, Size size) {
    final low = values.reduce(math.min), span = math.max(values.reduce(math.max) - low, .1);
    Offset point(int i) => Offset(6 + i / (values.length - 1) * (size.width - 12), size.height - 8 - (values[i] - low) / span * (size.height - 16));
    final hair = Paint()..color = c.stroke;
    for (final y in [8.0, size.height / 2, size.height - .5]) {
      canvas.drawLine(Offset(0, y), Offset(size.width, y), hair);
    }
    final line = Path()..addPolygon([for (var i = 0; i < values.length; i++) point(i)], false);
    final area = Path.from(line)
      ..lineTo(size.width - 6, size.height)
      ..lineTo(6, size.height)
      ..close();
    canvas.drawPath(area, Paint()..color = c.brand.withValues(alpha: .1));
    canvas.drawPath(
      line,
      Paint()
        ..color = c.brand
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2
        ..strokeCap = StrokeCap.round
        ..strokeJoin = StrokeJoin.round,
    );
    final p = point(at);
    if (touched) canvas.drawLine(Offset(p.dx, 0), Offset(p.dx, size.height), Paint()..color = c.ink3);
    canvas.drawCircle(p, 6, Paint()..color = c.surface);
    canvas.drawCircle(p, 4, Paint()..color = c.brand);
  }

  @override
  bool shouldRepaint(_LinePainter old) => old.at != at || old.touched != touched || old.c != c || old.values != values;
}

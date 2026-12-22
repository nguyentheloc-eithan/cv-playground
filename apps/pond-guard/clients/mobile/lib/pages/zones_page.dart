import 'dart:math';

import 'package:flutter/material.dart';

import '../api.dart';
import '../main.dart';

/// Draw the water and bank outlines on a picture from the camera.
class ZonesPage extends StatefulWidget {
  const ZonesPage({super.key, required this.api, required this.aspectRatio});
  final Api api;
  final double aspectRatio;

  @override
  State<ZonesPage> createState() => _ZonesPageState();
}

class _ZonesPageState extends State<ZonesPage> {
  Zones? _zones;
  String _active = 'water';
  int? _held;
  String? _error;
  bool _busy = false, _changed = false;
  final _stamp = DateTime.now().millisecondsSinceEpoch; // a new picture every time the page opens

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final zones = await widget.api.zones();
      if (mounted) setState(() => _zones = zones);
    } on ApiError catch (e) {
      if (mounted) setState(() => _error = e.message);
    }
  }

  List<List<double>> get _points => _zones![_active]!;

  int? _pointAt(Offset p, Size size) {
    int? best;
    var distance = 28.0;
    for (final (i, q) in _points.indexed) {
      final d = (Offset(q[0] * size.width, q[1] * size.height) - p).distance;
      if (d < distance) (best, distance) = (i, d);
    }
    return best;
  }

  /// Where a new point belongs: on the closest side of the outline.
  int _sideFor(Offset p, Size size) {
    var best = 0, distance = double.infinity;
    for (var i = 0; i < _points.length; i++) {
      final a = Offset(_points[i][0] * size.width, _points[i][1] * size.height);
      final next = _points[(i + 1) % _points.length];
      final ab = Offset(next[0] * size.width, next[1] * size.height) - a, ap = p - a;
      final u = ab.distanceSquared == 0 ? 0.0 : ((ap.dx * ab.dx + ap.dy * ab.dy) / ab.distanceSquared).clamp(0.0, 1.0);
      final d = (p - (a + ab * u)).distance;
      if (d < distance) (best, distance) = (i + 1, d);
    }
    return best;
  }

  List<double> _share(Offset p, Size size) => [(p.dx / size.width).clamp(0, 1), (p.dy / size.height).clamp(0, 1)];

  Future<void> _save() async {
    setState(() => _busy = true);
    final saved = await attempt(context, () => widget.api.saveZones(_zones!), done: 'Đã lưu vùng');
    if (!mounted) return;
    setState(() => _busy = false);
    if (saved) Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Text('Vẽ vùng ao'),
      actions: [
        Padding(
          padding: const EdgeInsets.only(right: 12),
          child: FilledButton(onPressed: _changed && !_busy ? _save : null, child: const Text('Lưu')),
        ),
      ],
    ),
    body: SafeArea(
      child: _zones == null
          ? Center(child: _error == null ? const CircularProgressIndicator() : Text(_error!))
          : Column(
              children: [
                Padding(
                  padding: const EdgeInsets.all(12),
                  child: SegmentedButton<String>(
                    segments: const [
                      ButtonSegment(value: 'water', label: Text('Mặt nước'), icon: Icon(Icons.water)),
                      ButtonSegment(value: 'bank', label: Text('Bờ ao'), icon: Icon(Icons.grass)),
                    ],
                    selected: {_active},
                    onSelectionChanged: (s) => setState(() => _active = s.first),
                  ),
                ),
                Expanded(
                  child: Center(
                    child: AspectRatio(
                      aspectRatio: widget.aspectRatio,
                      child: LayoutBuilder(builder: (context, box) => _editor(box.biggest)),
                    ),
                  ),
                ),
                const Padding(
                  padding: EdgeInsets.all(16),
                  child: Text(
                    'Kéo chấm tròn để sửa. Chạm vào chỗ trống để thêm điểm, giữ lâu một chấm để xóa. '
                    'Vẽ mặt nước sát mép ao. Vùng bờ bao quanh mặt nước, rộng khoảng 1 m: người té ở đó được báo sớm.',
                  ),
                ),
              ],
            ),
    ),
  );

  Widget _editor(Size size) => GestureDetector(
    onPanDown: (d) => _held = _pointAt(d.localPosition, size),
    onPanUpdate: (d) {
      final i = _held;
      if (i == null) return;
      setState(() {
        _points[i] = _share(d.localPosition, size);
        _changed = true;
      });
    },
    onTapUp: (d) {
      if (_pointAt(d.localPosition, size) != null) return;
      setState(() {
        _points.insert(_sideFor(d.localPosition, size), _share(d.localPosition, size));
        _changed = true;
      });
    },
    onLongPressStart: (d) {
      final i = _pointAt(d.localPosition, size);
      if (i == null) return;
      if (_points.length <= 3) {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Mỗi vùng cần ít nhất 3 điểm.')));
        return;
      }
      setState(() {
        _points.removeAt(i);
        _changed = true;
      });
    },
    child: Stack(
      fit: StackFit.expand,
      children: [
        ColoredBox(
          color: Colors.black,
          child: Image.network(
            '${widget.api.url('api/snapshot.jpg?t=$_stamp')}',
            headers: widget.api.headers,
            fit: BoxFit.fill,
            errorBuilder: (_, _, _) => const Center(
              child: Text('Chưa có hình từ camera.', style: TextStyle(color: Colors.white)),
            ),
          ),
        ),
        CustomPaint(painter: _ZonePainter(_zones!, _active)),
      ],
    ),
  );
}

class _ZonePainter extends CustomPainter {
  _ZonePainter(this.zones, this.active);
  final Zones zones;
  final String active;

  @override
  void paint(Canvas canvas, Size size) {
    for (final name in ['bank', 'water']) {
      final on = name == active, color = name == 'water' ? const Color(0xFF4FC3F7) : const Color(0xFFFFD54F);
      final points = [for (final p in zones[name]!) Offset(p[0] * size.width, p[1] * size.height)];
      final path = Path()..addPolygon(points, true);
      if (on) canvas.drawPath(path, Paint()..color = color.withValues(alpha: 0.25));
      canvas.drawPath(
        path,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = on ? 3 : 1.5
          ..color = color,
      );
      if (!on) continue;
      final radius = min(9.0, size.width / 40);
      for (final p in points) {
        canvas.drawCircle(p, radius + 2, Paint()..color = Colors.black54);
        canvas.drawCircle(p, radius, Paint()..color = color);
      }
    }
  }

  @override
  bool shouldRepaint(_ZonePainter old) => true;
}

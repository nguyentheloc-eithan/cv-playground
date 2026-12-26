import 'dart:async';

import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api.dart';
import '../app_state.dart';
import '../labels.dart';
import '../moving_picture.dart';
import '../theme.dart';

/// Full screen and loud until someone accepts it.
class AlarmPage extends StatefulWidget {
  const AlarmPage({super.key, required this.state});
  final AppState state;

  @override
  State<AlarmPage> createState() => _AlarmPageState();
}

class _AlarmPageState extends State<AlarmPage> {
  bool _busy = false, _sure = false;
  String? _error;
  Timer? _doubt;
  late final Timer _second;
  late PondEvent _last = widget.state.urgent.first;

  /// Someone in the water comes before everything else.
  PondEvent get _event {
    final urgent = widget.state.urgent;
    if (urgent.isEmpty) return _last; // just answered: this page is about to close
    return _last = urgent.firstWhere((e) => e.inWater, orElse: () => urgent.first);
  }

  /// The same emergency can be reported more than once: the clock runs from the first report, and one answer is enough.
  List<PondEvent> get _same => _event.inWater
      ? [
          for (final e in widget.state.urgent)
            if (e.inWater && e.videoId == _event.videoId) e,
        ]
      : [_event];

  @override
  void initState() {
    super.initState();
    _second = Timer.periodic(const Duration(seconds: 1), (_) => setState(() {}));
  }

  @override
  void dispose() {
    _second.cancel();
    _doubt?.cancel();
    super.dispose();
  }

  /// Ending the alarm for someone in the water takes two presses, so that nobody ends it by accident.
  Future<void> _answer({required bool falseAlarm}) async {
    if (_event.inWater && !falseAlarm && !_sure) {
      setState(() => _sure = true);
      _doubt = Timer(const Duration(seconds: 5), () => setState(() => _sure = false));
      return;
    }
    _doubt?.cancel();
    setState(() {
      _busy = true;
      _sure = false;
    });
    try {
      await widget.state.accept(_same, falseAlarm: falseAlarm);
    } catch (e) {
      if (mounted) setState(() => _error = '$e');
    }
    if (mounted) setState(() => _busy = false);
  }

  Future<void> _call() async {
    try {
      if (await launchUrl(Uri.parse('tel:115'))) return;
    } catch (_) {
      // shown below
    }
    if (mounted) setState(() => _error = 'Máy này không gọi điện được. Dùng điện thoại khác gọi 115.');
  }

  Widget? _picture(PondEvent event) {
    final api = widget.state.api!;
    if (event.inWater) {
      return MovingPicture(
        api: api,
        path: event.videoId == null ? 'api/snapshot.jpg' : 'api/videos/${event.videoId}/preview.jpg',
        instead: event.hasSnapshot ? 'api/events/${event.id}/snapshot.jpg' : null,
      );
    }
    if (!event.hasSnapshot) return null;
    return Image.network(
      '${api.url('api/events/${event.id}/snapshot.jpg')}',
      headers: api.headers,
      errorBuilder: (_, _, _) => const Text('Không tải được ảnh.'),
    );
  }

  @override
  Widget build(BuildContext context) {
    final state = widget.state, event = _event, picture = _picture(event);
    final same = _same, more = state.urgent.length - same.length;
    final since = same.isEmpty ? event.time : same.last.time;
    final test = event.type == 'test';
    final white = OutlinedButton.styleFrom(
      foregroundColor: Colors.white,
      disabledForegroundColor: Colors.white70,
      side: const BorderSide(color: Colors.white54),
      minimumSize: const Size.fromHeight(48),
    );
    return Material(
      color: urgentRed,
      textStyle: const TextStyle(color: Colors.white, fontSize: 16, height: 1.4),
      child: Stack(
        fit: StackFit.expand,
        children: [
          const Ripples(color: Colors.white38, seconds: 3, center: Alignment(0, -0.6)),
          SafeArea(
            child: Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 640),
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(20, 12, 20, 12),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Expanded(
                        child: SingleChildScrollView(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(shortTitle(event), style: headline),
                              if (!test)
                                Text(
                                  _elapsed(since),
                                  semanticsLabel: 'Đã ${_elapsed(since)} từ lúc báo',
                                  style: const TextStyle(
                                    fontSize: 72,
                                    height: 1.15,
                                    fontWeight: FontWeight.w700,
                                    letterSpacing: -2,
                                    fontFeatures: tabular,
                                  ),
                                ),
                              Text(
                                test
                                    ? 'Đây là báo động thử.'
                                    : event.inWater
                                    ? 'Tính từ lúc báo. Chưa ai xác nhận đã lên bờ. Đến ngay.'
                                    : 'Tính từ lúc báo. Đến ngay.',
                                style: const TextStyle(fontWeight: FontWeight.w600),
                              ),
                              if (event.video != null) Text('Đây là video thử: ${event.video}'),
                              if (more > 0) Text('Còn $more báo động khác.'),
                              if (picture != null)
                                Padding(
                                  padding: const EdgeInsets.only(top: 16),
                                  child: ClipRRect(borderRadius: BorderRadius.circular(16), child: picture),
                                ),
                            ],
                          ),
                        ),
                      ),
                      if (_error != null) Padding(padding: const EdgeInsets.only(top: 12), child: Text(_error!)),
                      const SizedBox(height: 16),
                      FilledButton(
                        style: FilledButton.styleFrom(
                          backgroundColor: Colors.white,
                          foregroundColor: urgentRed,
                          minimumSize: const Size.fromHeight(64),
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
                          textStyle: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700),
                        ),
                        onPressed: _busy ? null : () => _answer(falseAlarm: false),
                        child: Text(
                          !event.inWater
                              ? 'Tôi đang tới'
                              : _sure
                              ? 'Chắc chắn? Bấm lần nữa'
                              : 'Đã đưa lên bờ an toàn',
                          textAlign: TextAlign.center,
                        ),
                      ),
                      const SizedBox(height: 12),
                      Row(
                        children: [
                          Expanded(
                            child: OutlinedButton.icon(
                              style: white,
                              icon: const Icon(Icons.call),
                              label: const Text('Gọi 115'),
                              onPressed: _call,
                            ),
                          ),
                          const SizedBox(width: 12),
                          Expanded(
                            child: OutlinedButton(
                              style: white,
                              onPressed: _busy ? null : () => _answer(falseAlarm: true),
                              child: const Text('Báo nhầm'),
                            ),
                          ),
                        ],
                      ),
                      if (!event.inWater)
                        TextButton(
                          style: TextButton.styleFrom(
                            foregroundColor: Colors.white,
                            disabledForegroundColor: Colors.white70,
                            minimumSize: const Size.fromHeight(44),
                          ),
                          onPressed: state.muted ? null : state.mute,
                          child: Text(state.muted ? 'Đã tắt tiếng' : 'Tắt tiếng'),
                        ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  static String _elapsed(DateTime since) {
    final s = DateTime.now().difference(since).inSeconds.clamp(0, 359999);
    return s < 3600
        ? '${s ~/ 60}:${(s % 60).toString().padLeft(2, '0')}'
        : '${s ~/ 3600} giờ ${(s % 3600 ~/ 60).toString().padLeft(2, '0')}';
  }
}

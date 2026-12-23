import 'dart:async';

import 'package:flutter/material.dart';

import '../api.dart';
import '../app_state.dart';
import '../labels.dart';
import '../main.dart';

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

  /// Someone in the water comes before everything else.
  PondEvent get _event {
    final urgent = widget.state.urgent;
    return urgent.firstWhere((e) => e.inWater, orElse: () => urgent.first);
  }

  @override
  void dispose() {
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
      await widget.state.accept(_event, falseAlarm: falseAlarm);
    } catch (e) {
      if (mounted) setState(() => _error = '$e');
    }
    if (mounted) setState(() => _busy = false);
  }

  static String _elapsed(DateTime since) {
    final s = DateTime.now().difference(since).inSeconds.clamp(0, 359999);
    return '${s ~/ 60}:${(s % 60).toString().padLeft(2, '0')}';
  }

  @override
  Widget build(BuildContext context) {
    final state = widget.state, event = _event, more = state.urgent.length - 1;
    const white = TextStyle(color: Colors.white, fontSize: 16);
    return Material(
      color: urgentRed,
      child: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 640),
            child: Padding(
              padding: const EdgeInsets.all(24),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Expanded(
                    child: SingleChildScrollView(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Icon(eventIcon(event), color: Colors.white, size: 56),
                          const SizedBox(height: 12),
                          Text(
                            eventTitle(event),
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 32,
                              height: 1.2,
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                          const SizedBox(height: 8),
                          Text(
                            '${clock(event.time)}, ${state.status!.cameraName}. '
                            '${event.type == 'test' ? 'Đây là báo động thử.' : 'Đến ngay. Cấp cứu: 115.'}',
                            style: white,
                          ),
                          if (event.inWater)
                            Text(
                              'Đã ít nhất ${_elapsed(event.time)}, chưa ai xác nhận đã lên bờ.',
                              style: white.copyWith(fontSize: 20, fontWeight: FontWeight.w700),
                            ),
                          if (more > 0) Text('Còn $more báo động khác.', style: white),
                          const SizedBox(height: 16),
                          if (event.hasSnapshot)
                            ClipRRect(
                              borderRadius: BorderRadius.circular(8),
                              child: Image.network(
                                '${state.api!.url('api/events/${event.id}/snapshot.jpg')}',
                                headers: state.api!.headers,
                                errorBuilder: (_, _, _) => const Text('Không tải được ảnh.', style: white),
                              ),
                            ),
                        ],
                      ),
                    ),
                  ),
                  if (_error != null)
                    Padding(
                      padding: const EdgeInsets.only(top: 12),
                      child: Text(_error!, style: white),
                    ),
                  const SizedBox(height: 16),
                  FilledButton(
                    style: FilledButton.styleFrom(
                      backgroundColor: Colors.white,
                      foregroundColor: urgentRed,
                      minimumSize: const Size.fromHeight(64),
                      textStyle: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700),
                    ),
                    onPressed: _busy ? null : () => _answer(falseAlarm: false),
                    child: Text(
                      !event.inWater
                          ? 'Tôi đang tới'
                          : _sure
                          ? 'Mọi người đã lên bờ? Bấm lần nữa'
                          : 'Đã đưa lên bờ an toàn',
                    ),
                  ),
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      for (final (label, action) in [
                        ('Báo nhầm', _busy ? null : () => _answer(falseAlarm: true)),
                        if (!event.inWater)
                          (state.muted ? 'Đã tắt tiếng' : 'Tắt tiếng', state.muted ? null : state.mute),
                      ])
                        Expanded(
                          child: TextButton(
                            style: TextButton.styleFrom(
                              foregroundColor: Colors.white,
                              disabledForegroundColor: Colors.white70,
                              minimumSize: const Size.fromHeight(48),
                            ),
                            onPressed: action,
                            child: Text(label),
                          ),
                        ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

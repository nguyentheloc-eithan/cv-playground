import 'package:flutter/material.dart';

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
  bool _busy = false;
  String? _error;

  Future<void> _answer({required bool falseAlarm}) async {
    setState(() => _busy = true);
    try {
      await widget.state.accept(widget.state.urgent.first, falseAlarm: falseAlarm);
    } catch (e) {
      if (mounted) setState(() => _error = '$e');
    }
    if (mounted) setState(() => _busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final state = widget.state, event = state.urgent.first, more = state.urgent.length - 1;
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
                    child: const Text('Tôi đang tới'),
                  ),
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      for (final (label, action) in [
                        ('Báo nhầm', _busy ? null : () => _answer(falseAlarm: true)),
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

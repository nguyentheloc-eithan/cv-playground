import 'package:flutter/material.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';

import 'api.dart';
import 'theme.dart';

/// One scan in the people log.
class EventCard extends StatelessWidget {
  const EventCard({super.key, required this.api, required this.event});
  final Api api;
  final Map<String, dynamic> event;

  @override
  Widget build(BuildContext context) {
    final (label, color, soft) = switch ((event['kind'], event['verdict'])) {
      ('watchlist', _) => ('Watch list', Sv.danger, Sv.dangerSoft),
      (_, 'known') => ('Known', Sv.success, Sv.successSoft),
      (_, 'uncertain') => ('Check', Sv.warning, Sv.warningSoft),
      _ => ('Unknown', Sv.danger, Sv.dangerSoft),
    };
    return _Card(
      child: Row(
        spacing: 12,
        children: [
          _Snapshot(api: api, name: event['snap'] as String?),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                _Title(event['name'] as String? ?? 'Unknown person'),
                _Meta('${event['camera']}'),
                _Meta(_time(event['ts'] as num)),
              ],
            ),
          ),
          _Pill(label, color, soft),
        ],
      ),
    );
  }
}

/// One security alert: watch list, tamper, camera offline or unknown person.
class AlertCard extends StatelessWidget {
  const AlertCard({
    super.key,
    required this.api,
    required this.alert,
    this.onAcknowledge,
  });
  final Api api;
  final Map<String, dynamic> alert;
  final VoidCallback? onAcknowledge;

  @override
  Widget build(BuildContext context) {
    final title = switch (alert['kind']) {
      'watchlist' => 'Watch-list match',
      'tamper' => 'Camera tampered',
      'offline' => 'Camera offline',
      'unknown' => 'Unknown person',
      _ => 'Security alert',
    };
    final level = alert['level'];
    return _Card(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        spacing: 8,
        children: [
          Row(
            spacing: 12,
            children: [
              _Snapshot(api: api, name: alert['snap'] as String?),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [_Title(title), _Meta(_time(alert['ts'] as num))],
                ),
              ),
              if (alert['acked'] == true)
                const _Pill('Seen', Sv.textSecondary, Sv.surfaceMuted)
              else if (level == 'info')
                const _Pill('Info', Sv.textSecondary, Sv.surfaceMuted)
              else
                _Pill(
                  level == 'critical' ? 'Critical' : 'High',
                  Sv.danger,
                  Sv.dangerSoft,
                ),
            ],
          ),
          Text('${alert['text']}'),
          if (onAcknowledge != null)
            OutlinedButton(
              onPressed: onAcknowledge,
              child: const Text('Acknowledge'),
            ),
        ],
      ),
    );
  }
}

class NoticeBanner extends StatelessWidget {
  const NoticeBanner({
    super.key,
    required this.text,
    required this.color,
    required this.soft,
  });
  final String text;
  final Color color;
  final Color soft;

  @override
  Widget build(BuildContext context) => Container(
    width: double.infinity,
    color: soft,
    padding: const EdgeInsets.all(12),
    child: Text(
      text,
      style: TextStyle(color: color, fontWeight: FontWeight.w600),
    ),
  );
}

String _time(num seconds) {
  final t = DateTime.fromMillisecondsSinceEpoch((seconds * 1000).round());
  String two(int n) => n.toString().padLeft(2, '0');
  return '${two(t.day)}/${two(t.month)} '
      '${two(t.hour)}:${two(t.minute)}:${two(t.second)}';
}

class _Snapshot extends StatelessWidget {
  const _Snapshot({required this.api, required this.name});
  final Api api;
  final String? name;

  @override
  Widget build(BuildContext context) {
    const placeholder = ColoredBox(
      color: Sv.surfaceMuted,
      child: Icon(LucideIcons.user, color: Sv.textMuted),
    );
    return ClipRRect(
      borderRadius: BorderRadius.circular(Sv.radiusMd),
      child: SizedBox.square(
        dimension: 48,
        child: name == null
            ? placeholder
            : Image.network(
                api.snapUrl(name!),
                headers: api.headers,
                fit: BoxFit.cover,
                errorBuilder: (_, _, _) => placeholder,
              ),
      ),
    );
  }
}

class _Card extends StatelessWidget {
  const _Card({required this.child});
  final Widget child;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(16),
    decoration: BoxDecoration(
      color: Sv.surface,
      borderRadius: BorderRadius.circular(Sv.radiusXl),
      boxShadow: Sv.cardShadow,
    ),
    child: child,
  );
}

class _Title extends StatelessWidget {
  const _Title(this.text);
  final String text;

  @override
  Widget build(BuildContext context) =>
      Text(text, style: const TextStyle(fontWeight: FontWeight.w600));
}

class _Meta extends StatelessWidget {
  const _Meta(this.text);
  final String text;

  @override
  Widget build(BuildContext context) => Text(
    text,
    style: const TextStyle(
      fontSize: 12,
      color: Sv.textMuted,
      fontFeatures: Sv.tabular,
    ),
  );
}

class _Pill extends StatelessWidget {
  const _Pill(this.label, this.color, this.soft);
  final String label;
  final Color color;
  final Color soft;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
    decoration: ShapeDecoration(color: soft, shape: const StadiumBorder()),
    child: Text(
      label,
      style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: color),
    ),
  );
}

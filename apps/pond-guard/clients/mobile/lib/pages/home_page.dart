import 'package:flutter/material.dart';

import '../app_state.dart';
import '../labels.dart';
import '../live_view.dart';
import '../main.dart';
import 'zones_page.dart';

class HomePage extends StatelessWidget {
  const HomePage({super.key, required this.state});
  final AppState state;

  /// The one line that matters: is the pond being watched right now?
  (bool, String, String) _verdict() {
    final s = state.status;
    if (state.unreachable) return (false, 'Không liên lạc được máy chủ', state.error!);
    if (s == null) return (true, 'Đang kết nối…', '');
    if (s.cameraState == 'none') {
      return (
        true,
        'Chưa có camera',
        'Ao chưa được theo dõi. Thử bằng video trên website, hoặc cấu hình camera trong config.json.',
      );
    }
    if (s.cameraState == 'connecting') return (true, 'Đang mở camera…', '');
    if (s.cameraProblem != null) {
      return (false, 'Ao không được theo dõi', '${problemText(s.cameraProblem!)}. Kiểm tra camera và config.json.');
    }
    if (s.engineOffline) {
      return (false, 'Có thể bỏ sót người', 'Một bộ nhận diện không chạy. Chạy lại run.sh trên máy chủ.');
    }
    if (s.maintenance > Duration.zero) {
      return (
        true,
        'Đang bảo trì ao',
        'Tạm tắt báo rơi xuống nước, tự bật lại sau ${s.maintenance.inMinutes + 1} phút.',
      );
    }
    return (true, 'Ao đang được theo dõi', '${s.width}×${s.height}, ${s.cameraFps.round()} hình/giây');
  }

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme, text = Theme.of(context).textTheme;
    final s = state.status, resting = (s?.maintenance ?? Duration.zero) > Duration.zero;
    final (good, title, detail) = _verdict();
    final ratio = s?.width == null ? 16 / 9 : s!.width! / s.height!;
    return LayoutBuilder(
      builder: (context, box) => ListView(
        children: [
          Center(
            child: ConstrainedBox(
              constraints: BoxConstraints(maxHeight: box.maxHeight * 0.68),
              child: AspectRatio(
                aspectRatio: ratio,
                child: s?.cameraState == 'none'
                    ? ColoredBox(
                        color: colors.surfaceContainerHighest,
                        child: Icon(Icons.videocam_off, size: 56, color: colors.onSurfaceVariant),
                      )
                    : LiveView(api: state.api!),
              ),
            ),
          ),
          ColoredBox(
            color: good ? colors.primaryContainer : colors.error,
            child: ListTile(
              contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
              iconColor: good ? colors.onPrimaryContainer : colors.onError,
              textColor: good ? colors.onPrimaryContainer : colors.onError,
              leading: Icon(
                s?.cameraState == 'none'
                    ? Icons.info
                    : good
                    ? (resting ? Icons.cleaning_services : Icons.verified_user)
                    : Icons.error,
              ),
              title: Text(title, style: const TextStyle(fontWeight: FontWeight.w600)),
              subtitle: detail.isEmpty ? null : Text(detail),
            ),
          ),
          for (final problem in [s?.configError, s?.alertError].nonNulls)
            ListTile(
              leading: Icon(Icons.warning_amber, color: colors.error),
              title: Text(problem),
            ),
          Padding(
            padding: const EdgeInsets.all(16),
            child: Wrap(
              spacing: 12,
              runSpacing: 12,
              children: [
                FilledButton.tonalIcon(
                  icon: Icon(resting ? Icons.play_arrow : Icons.cleaning_services),
                  label: Text(resting ? 'Theo dõi lại ngay' : 'Dọn ao 60 phút'),
                  onPressed: s == null
                      ? null
                      : () => attempt(context, () async {
                          await state.api!.maintenance(resting ? 0 : 60);
                          await state.refresh();
                        }),
                ),
                FilledButton.tonalIcon(
                  icon: const Icon(Icons.polyline),
                  label: const Text('Vẽ vùng ao'),
                  onPressed: () => Navigator.push(
                    context,
                    MaterialPageRoute<void>(
                      builder: (_) => ZonesPage(api: state.api!, aspectRatio: ratio),
                    ),
                  ),
                ),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
            child: Text(
              'Camera chỉ giúp người tới nhanh hơn, có thể bỏ sót. Vẫn cần rào hoặc lưới che ao và người trông trẻ.',
              style: text.bodySmall?.copyWith(color: colors.onSurfaceVariant),
            ),
          ),
        ],
      ),
    );
  }
}

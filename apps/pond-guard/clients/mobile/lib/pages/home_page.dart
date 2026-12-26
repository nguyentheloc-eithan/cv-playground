import 'package:flutter/material.dart';

import '../app_state.dart';
import '../labels.dart';
import '../live_view.dart';
import '../main.dart';
import '../theme.dart';
import '../watch.dart';
import 'events_page.dart';
import 'settings_page.dart';

enum _Mood { good, wait, bad }

class HomePage extends StatelessWidget {
  const HomePage({super.key, required this.state, required this.openVideos});
  final AppState state;
  final VoidCallback openVideos;

  /// The one line that matters: is the pond being watched right now?
  (_Mood, String, String) _verdict() {
    final s = state.status;
    if (state.unreachable) return (_Mood.bad, 'Mất liên lạc', '${state.error!} Ao có thể không được theo dõi.');
    if (s == null) return (_Mood.wait, 'Đang kết nối', 'Đang tìm máy chủ trong nhà.');
    if (s.cameraState == 'none') {
      return (_Mood.wait, 'Chưa có camera', 'Ao chưa được theo dõi. Bạn có thể thử hệ thống bằng một video.');
    }
    if (s.cameraState == 'connecting') return (_Mood.wait, 'Đang mở camera', 'Chờ hình đầu tiên.');
    if (s.cameraProblem != null) {
      return (_Mood.bad, 'Ao không được theo dõi', '${problemText(s.cameraProblem!)}. Kiểm tra camera và config.json.');
    }
    if (s.engineOffline) {
      return (_Mood.bad, 'Có thể bỏ sót người', 'Một bộ nhận diện không chạy. Chạy lại run.sh trên máy chủ.');
    }
    if (s.maintenance > Duration.zero) {
      return (
        _Mood.wait,
        'Đang dọn ao',
        'Tạm không báo người rơi xuống nước. Tự bật lại sau ${s.maintenance.inMinutes + 1} phút.',
      );
    }
    if (!s.waterFound) return (_Mood.wait, 'Đang tìm mặt nước', 'Hiện mới chỉ kiểm tra người té ngã.');
    return (_Mood.good, 'Đang canh ao', 'Người, cá và đồ vật đều được theo dõi.');
  }

  @override
  Widget build(BuildContext context) {
    final s = state.status, resting = (s?.maintenance ?? Duration.zero) > Duration.zero;
    final (mood, title, detail) = _verdict();
    final color = switch (mood) {
      _Mood.good => aqua,
      _Mood.wait => amber,
      _Mood.bad => coral,
    };
    final noCamera = s == null || s.cameraState == 'none';
    final top = MediaQuery.paddingOf(context).top;
    return LayoutBuilder(
      builder: (context, box) {
        final ratio = s?.width == null ? 16 / 9 : s!.width! / s.height!;
        final tall = noCamera
            ? box.maxHeight * 0.42
            : (box.maxWidth / ratio + top + 56).clamp(0.0, box.maxHeight * 0.68);
        return ListView(
          padding: EdgeInsets.zero,
          children: [
            SizedBox(
              height: tall,
              child: Stack(
                fit: StackFit.expand,
                children: [
                  if (noCamera)
                    PondHero(lost: mood == _Mood.bad)
                  else
                    Padding(
                      padding: EdgeInsets.only(top: top + 56),
                      child: LiveView(api: state.api!),
                    ),
                  Positioned(
                    top: top,
                    left: 20,
                    right: 8,
                    height: 56,
                    child: Row(
                      children: [
                        const Text('Pond Guard', style: section),
                        const Spacer(),
                        IconButton(
                          tooltip: 'Cài đặt',
                          icon: const Icon(Icons.tune),
                          onPressed: () => Navigator.push(
                            context,
                            MaterialPageRoute<void>(
                              builder: (_) => Scaffold(
                                appBar: AppBar(),
                                body: ListenableBuilder(
                                  listenable: state,
                                  builder: (_, _) => SettingsPage(state: state),
                                ),
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(20, 20, 20, 24),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Semantics(
                    liveRegion: true,
                    child: Text(title, style: headline.copyWith(color: color)),
                  ),
                  const SizedBox(height: 8),
                  Text(detail, style: const TextStyle(fontSize: 16, height: 1.4, color: mist)),
                  const SizedBox(height: 20),
                  if (s != null) _Checks(state: state),
                  for (final problem in [s?.configError, s?.alertError].nonNulls)
                    Padding(
                      padding: const EdgeInsets.only(top: 12),
                      child: Text(problem, style: const TextStyle(color: coral)),
                    ),
                  const SizedBox(height: 20),
                  if (noCamera)
                    FilledButton.icon(
                      style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(52)),
                      icon: const Icon(Icons.play_circle_outline),
                      label: const Text('Thử bằng video'),
                      onPressed: s == null ? null : openVideos,
                    )
                  else
                    OutlinedButton.icon(
                      style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(48)),
                      icon: Icon(resting ? Icons.play_arrow : Icons.cleaning_services_outlined),
                      label: Text(resting ? 'Theo dõi lại ngay' : 'Dọn ao trong 60 phút'),
                      onPressed: () => attempt(context, () async {
                        await state.api!.maintenance(resting ? 0 : 60);
                        await state.refresh();
                      }),
                    ),
                  if (state.recent.isNotEmpty) ...[
                    const SizedBox(height: 32),
                    const Text('Mới nhất', style: section),
                    const SizedBox(height: 4),
                    for (final e in state.recent.take(3)) EventRow(api: state.api!, event: e),
                  ],
                  const SizedBox(height: 24),
                  const Text(
                    'Camera có thể bỏ sót. Vẫn cần rào hoặc lưới che ao và người trông trẻ.',
                    style: TextStyle(fontSize: 12, height: 1.4, color: mist),
                  ),
                ],
              ),
            ),
          ],
        );
      },
    );
  }
}

/// Everything an alarm depends on, at a glance.
class _Checks extends StatelessWidget {
  const _Checks({required this.state});
  final AppState state;

  @override
  Widget build(BuildContext context) {
    final s = state.status!, lost = state.unreachable;
    final camera = !lost && s.cameraState == 'online' && s.cameraProblem == null;
    final locked = Watch.supported && state.watching && state.noticesAllowed;
    return Container(
      padding: const EdgeInsets.symmetric(vertical: 12),
      decoration: BoxDecoration(color: surface, borderRadius: BorderRadius.circular(16)),
      child: Row(
        children: [
          for (final (icon, name, value, good) in [
            (
              Icons.videocam_outlined,
              'Camera',
              camera ? '${s.cameraFps.round()} hình/s' : (s.cameraState == 'none' ? 'Chưa có' : 'Có lỗi'),
              camera,
            ),
            (
              Icons.visibility_outlined,
              'AI',
              lost || s.engineOffline ? 'Có lỗi' : 'Sẵn sàng',
              !lost && !s.engineOffline,
            ),
            (Icons.lock_outline, 'Khi khóa máy', locked ? 'Vẫn reo' : 'Không reo', locked),
          ])
            Expanded(
              child: Column(
                children: [
                  Icon(icon, size: 24, color: good ? aqua : amber),
                  const SizedBox(height: 4),
                  Text(
                    value,
                    style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600, fontFeatures: tabular),
                  ),
                  Text(name, style: const TextStyle(fontSize: 12, color: mist)),
                ],
              ),
            ),
        ],
      ),
    );
  }
}

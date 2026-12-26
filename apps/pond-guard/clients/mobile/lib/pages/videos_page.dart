import 'dart:async';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:video_player/video_player.dart';

import '../api.dart';
import '../app_state.dart';
import '../labels.dart';
import '../main.dart';
import '../moving_picture.dart';
import '../theme.dart';

String _stateText(PondVideo v) => switch (v.state) {
  'queued' => 'Đang chờ',
  'running' => 'Đang phân tích ${(v.progress * 100).round()}%',
  'done' => v.events.isEmpty ? 'Xong, không có sự kiện' : 'Xong, ${v.events.length} sự kiện',
  'failed' => 'Lỗi',
  _ => 'Đã dừng',
};

/// Test without a camera: send a video and see what the system finds in it.
class VideosPage extends StatefulWidget {
  const VideosPage({super.key, required this.state});
  final AppState state;

  @override
  State<VideosPage> createState() => _VideosPageState();
}

class _VideosPageState extends State<VideosPage> {
  List<PondVideo>? _videos;
  String? _error;
  Timer? _timer;

  @override
  void initState() {
    super.initState();
    _load();
    _timer = Timer.periodic(const Duration(seconds: 2), (_) => _load());
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  Future<void> _load() async {
    try {
      final videos = await widget.state.api!.videos();
      if (mounted) {
        setState(() {
          _videos = videos;
          _error = null;
        });
      }
    } on ApiError catch (e) {
      if (mounted) setState(() => _error = e.message);
    }
  }

  Future<void> _pick() => attempt(context, () async {
    final file = await ImagePicker().pickVideo(source: ImageSource.gallery);
    if (file == null) return;
    final video = await widget.state.send(file.name, file.openRead(), await file.length());
    if (mounted) _open(video);
  });

  Future<void> _open(PondVideo video) async {
    await Navigator.push(
      context,
      MaterialPageRoute<void>(
        builder: (_) => VideoPage(api: widget.state.api!, video: video),
      ),
    );
    if (mounted) _load();
  }

  @override
  Widget build(BuildContext context) {
    final upload = widget.state.upload, videos = _videos, api = widget.state.api!;
    final colors = Theme.of(context).colorScheme;
    return ListView(
      padding: EdgeInsets.fromLTRB(20, MediaQuery.paddingOf(context).top + 12, 20, 24),
      children: [
        const PageTitle('Video thử'),
        Padding(
          padding: const EdgeInsets.only(bottom: 16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              FilledButton.icon(
                style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(52)),
                icon: const Icon(Icons.upload),
                label: const Text('Chọn video để thử'),
                onPressed: upload == null ? _pick : null,
              ),
              if (upload != null) ...[
                const SizedBox(height: 16),
                LinearProgressIndicator(value: upload.share),
                const SizedBox(height: 8),
                Text(
                  upload.share < 1
                      ? 'Đang tải lên ${(upload.share * 100).round()}%. Giữ app mở.'
                      : 'Đang kiểm tra video…',
                ),
              ],
              if (_error != null) ...[const SizedBox(height: 16), Text(_error!, style: TextStyle(color: colors.error))],
            ],
          ),
        ),
        if (videos == null && _error == null) const Center(child: CircularProgressIndicator()),
        if (videos != null && videos.isEmpty && upload == null)
          const Padding(
            padding: EdgeInsets.all(24),
            child: Text(
              'Chưa có video nào. Quay cố định từ trên cao, thấy trọn ao và khoảng 1 m bờ. '
              'Đừng để ai diễn cảnh rơi xuống nước, hãy dùng hình nộm.',
              textAlign: TextAlign.center,
            ),
          ),
        for (final v in videos ?? const <PondVideo>[])
          InkWell(
            borderRadius: BorderRadius.circular(12),
            onTap: () => _open(v),
            child: Padding(
              padding: const EdgeInsets.symmetric(vertical: 8),
              child: Row(
                children: [
                  Preview(
                    url: api.url('api/videos/${v.id}/first.jpg'),
                    headers: api.headers,
                    icon: Icons.movie_outlined,
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          v.name,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          '${_stateText(v)}${v.events.any((e) => e.urgent) ? ', có khẩn cấp' : ''}',
                          style: TextStyle(
                            fontSize: 12,
                            color: v.events.any((e) => e.urgent) ? coral : mist,
                            fontFeatures: tabular,
                          ),
                        ),
                        if (v.busy) ...[
                          const SizedBox(height: 8),
                          LinearProgressIndicator(value: v.state == 'queued' ? null : v.progress),
                        ],
                      ],
                    ),
                  ),
                  const Icon(Icons.chevron_right, color: mist),
                ],
              ),
            ),
          ),
      ],
    );
  }
}

class VideoPage extends StatefulWidget {
  const VideoPage({super.key, required this.api, required this.video});
  final Api api;
  final PondVideo video;

  @override
  State<VideoPage> createState() => _VideoPageState();
}

class _VideoPageState extends State<VideoPage> {
  late PondVideo _video = widget.video;
  VideoPlayerController? _player;
  Timer? _timer;
  bool _failed = false;

  @override
  void initState() {
    super.initState();
    _follow();
  }

  void _follow() {
    _timer?.cancel();
    if (_video.busy) {
      _timer = Timer.periodic(const Duration(seconds: 1), (_) => _load());
    } else if (_video.state == 'done') {
      _play();
    }
  }

  Future<void> _load() async {
    try {
      final now = await widget.api.video(_video.id);
      if (!mounted) return;
      final ended = _video.busy && !now.busy;
      setState(() => _video = now);
      if (ended) _follow();
    } on ApiError {
      return; // next tick tries again
    }
  }

  Future<void> _play() async {
    final player = _player = VideoPlayerController.networkUrl(
      widget.api.url('api/videos/${_video.id}/result.mp4'),
      httpHeaders: widget.api.headers,
      videoPlayerOptions: VideoPlayerOptions(mixWithOthers: true), // must not stop the alarm or the watch
    );
    try {
      await player.initialize();
      player.addListener(() {
        if (mounted) setState(() {});
      });
    } catch (_) {
      _failed = true;
    }
    if (mounted) setState(() {});
  }

  Future<void> _again() => attempt(context, () async {
    await widget.api.analyze(_video.id);
    await _player?.dispose();
    _player = null;
    _video = await widget.api.video(_video.id);
    if (mounted) setState(_follow);
  });

  Future<void> _delete() async {
    final sure = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Xóa video này?'),
        content: Text('"${_video.name}" và kết quả của nó sẽ bị xóa khỏi máy tính.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Hủy')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Xóa')),
        ],
      ),
    );
    if (sure != true || !mounted) return;
    if (await attempt(context, () => widget.api.deleteVideo(_video.id)) && mounted) Navigator.pop(context);
  }

  @override
  void dispose() {
    _timer?.cancel();
    _player?.dispose();
    super.dispose();
  }

  Widget _media() {
    final player = _player;
    if (_video.busy) {
      return MovingPicture(
        key: ValueKey(_video.state),
        api: widget.api,
        path: 'api/videos/${_video.id}/preview.jpg',
        instead: 'api/videos/${_video.id}/first.jpg',
      );
    }
    if (player == null || !player.value.isInitialized) {
      return Image.network(
        '${widget.api.url('api/videos/${_video.id}/first.jpg')}',
        headers: widget.api.headers,
        errorBuilder: (_, _, _) => const SizedBox(height: 120),
      );
    }
    final playing = player.value.isPlaying;
    return Column(
      children: [
        AspectRatio(aspectRatio: player.value.aspectRatio, child: VideoPlayer(player)),
        Row(
          children: [
            IconButton(
              tooltip: playing ? 'Dừng' : 'Phát',
              icon: Icon(playing ? Icons.pause : Icons.play_arrow),
              onPressed: () => playing ? player.pause() : player.play(),
            ),
            Expanded(child: VideoProgressIndicator(player, allowScrubbing: true)),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 12),
              child: Text('${minutes(player.value.position)} / ${minutes(player.value.duration)}'),
            ),
          ],
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final v = _video, colors = Theme.of(context).colorScheme;
    return Scaffold(
      appBar: AppBar(
        title: Text(v.name),
        actions: [IconButton(tooltip: 'Xóa video', icon: const Icon(Icons.delete_outline), onPressed: _delete)],
      ),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 900),
            child: ListView(
              children: [
                if (v.busy) LinearProgressIndicator(value: v.state == 'queued' ? null : v.progress),
                _media(),
                if (v.waterSince != null)
                  Container(
                    color: urgentRed,
                    padding: const EdgeInsets.all(16),
                    child: Text(
                      'Có thể có người dưới nước: phát hiện lúc ${minutes(v.waterSince!)}, '
                      'đã ít nhất ${minutes(v.waterUntil! - v.waterSince!)}, chưa ai xác nhận đã lên bờ.',
                      style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w600),
                    ),
                  ),
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 16, 16, 0),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(_stateText(v), style: Theme.of(context).textTheme.titleMedium),
                      if (v.error != null) Text(v.error!, style: TextStyle(color: colors.error)),
                      if (_failed) const Text('Không phát được video kết quả.'),
                      if (v.state == 'done' && v.water == false)
                        const Text('Không thấy mặt nước trong video, nên chỉ kiểm tra người té ngã.'),
                      for (final w in v.warnings) Text(w, style: TextStyle(color: colors.onSurfaceVariant)),
                    ],
                  ),
                ),
                for (final e in v.events)
                  ListTile(
                    leading: Text(minutes(e.at), style: const TextStyle(fontWeight: FontWeight.w600)),
                    title: Text(videoEventTitle(e), style: e.urgent ? TextStyle(color: colors.error) : null),
                    subtitle: Text(e.urgent ? 'Khẩn cấp' : 'Báo thường'),
                    onTap: _player?.value.isInitialized ?? false
                        ? () async {
                            final from = e.at - const Duration(seconds: 2);
                            await _player!.seekTo(from.isNegative ? Duration.zero : from);
                            await _player!.play();
                          }
                        : null,
                  ),
                Padding(
                  padding: const EdgeInsets.all(16),
                  child: OutlinedButton(
                    onPressed: v.busy
                        ? () => attempt(context, () async {
                            await widget.api.cancel(v.id);
                            await _load();
                          })
                        : _again,
                    child: Text(v.busy ? 'Dừng' : 'Phân tích lại'),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

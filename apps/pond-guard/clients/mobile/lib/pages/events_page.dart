import 'dart:async';

import 'package:flutter/material.dart';
import 'package:video_player/video_player.dart';

import '../api.dart';
import '../app_state.dart';
import '../labels.dart';
import '../main.dart';
import '../theme.dart';

class EventsPage extends StatefulWidget {
  const EventsPage({super.key, required this.state});
  final AppState state;

  @override
  State<EventsPage> createState() => _EventsPageState();
}

class _EventsPageState extends State<EventsPage> {
  List<PondEvent>? _events;
  String? _error;
  bool _more = false, _loading = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load({bool next = false}) async {
    if (_loading) return;
    _loading = true;
    try {
      final page = await widget.state.api!.events(before: next ? _events!.last.id : null);
      if (!mounted) return;
      setState(() {
        _events = [if (next) ..._events!, ...page];
        _more = page.length == 30;
        _error = null;
      });
    } on ApiError catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      _loading = false;
    }
  }

  @override
  Widget build(BuildContext context) {
    final events = _events, api = widget.state.api!;
    if (events == null && _error == null) return const Center(child: CircularProgressIndicator());
    if (events == null || events.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(_error ?? 'Chưa có sự kiện nào.', textAlign: TextAlign.center),
              const SizedBox(height: 12),
              FilledButton.tonal(onPressed: _load, child: const Text('Tải lại')),
            ],
          ),
        ),
      );
    }
    return RefreshIndicator(
      onRefresh: _load,
      child: ListView.builder(
        padding: EdgeInsets.fromLTRB(20, MediaQuery.paddingOf(context).top + 12, 20, 0),
        itemCount: events.length + 2,
        itemBuilder: (context, row) {
          if (row == 0) return const PageTitle('Sự kiện');
          final i = row - 1;
          if (i == events.length) {
            if (_error != null) {
              return ListTile(title: Text(_error!), trailing: const Icon(Icons.refresh), onTap: _load);
            }
            if (!_more) return const SizedBox(height: 24);
            _load(next: true);
            return const Padding(
              padding: EdgeInsets.all(16),
              child: Center(child: CircularProgressIndicator()),
            );
          }
          return EventRow(api: api, event: events[i], onBack: _load);
        },
      ),
    );
  }
}

class EventRow extends StatelessWidget {
  const EventRow({super.key, required this.api, required this.event, this.onBack});
  final Api api;
  final PondEvent event;
  final VoidCallback? onBack;

  @override
  Widget build(BuildContext context) {
    final e = event;
    final notes = [
      clock(e.time),
      if (e.ackedBy != null) '${e.ackedBy} đã nhận',
      if (e.correct != null) e.correct! ? 'Báo đúng' : 'Báo nhầm',
    ];
    return InkWell(
      borderRadius: BorderRadius.circular(12),
      onTap: () async {
        await Navigator.push(
          context,
          MaterialPageRoute<void>(
            builder: (_) => EventPage(api: api, event: e),
          ),
        );
        onBack?.call();
      },
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 8),
        child: Row(
          children: [
            Preview(
              url: e.hasSnapshot ? api.url('api/events/${e.id}/snapshot.jpg') : null,
              headers: api.headers,
              icon: eventIcon(e),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      if (e.urgent)
                        const Padding(
                          padding: EdgeInsets.only(right: 4),
                          child: Icon(Icons.warning_rounded, size: 16, color: coral, semanticLabel: 'Khẩn cấp'),
                        ),
                      Expanded(
                        child: Text(
                          shortTitle(e),
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            fontSize: 16,
                            height: 1.25,
                            fontWeight: FontWeight.w600,
                            color: e.urgent ? coral : foam,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 4),
                  Text(
                    [...notes, if (e.video != null) 'Video thử'].join(' · '),
                    style: const TextStyle(fontSize: 12, color: mist, fontFeatures: tabular),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class EventPage extends StatefulWidget {
  const EventPage({super.key, required this.api, required this.event});
  final Api api;
  final PondEvent event;

  @override
  State<EventPage> createState() => _EventPageState();
}

class _EventPageState extends State<EventPage> {
  late PondEvent _event = widget.event;
  VideoPlayerController? _video;
  Timer? _wait;
  bool _failed = false;

  bool get _clipComing =>
      !_event.hasClip && _event.hasSnapshot && DateTime.now().difference(_event.time).inSeconds < 60;

  @override
  void initState() {
    super.initState();
    if (_event.hasClip) {
      _play();
    } else if (_clipComing && _event.type != 'test') {
      // The clip includes the seconds after the event, so it is saved a little later.
      _wait = Timer.periodic(const Duration(seconds: 3), (timer) async {
        if (!_clipComing) return timer.cancel();
        try {
          final found = (await widget.api.events(before: _event.id + 1)).first;
          if (!mounted || !found.hasClip) return;
          timer.cancel();
          setState(() => _event = found);
          _play();
        } on ApiError {
          return; // next tick tries again
        }
      });
    }
  }

  Future<void> _play() async {
    final video = VideoPlayerController.networkUrl(
      widget.api.url('api/events/${_event.id}/clip.mp4'),
      httpHeaders: widget.api.headers,
    );
    _video = video;
    try {
      await video.initialize();
      await video.setLooping(true);
      await video.play();
    } catch (_) {
      _failed = true;
    }
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    _wait?.cancel();
    _video?.dispose();
    super.dispose();
  }

  Widget _media() {
    final video = _video;
    if (video != null && video.value.isInitialized) {
      return AspectRatio(
        aspectRatio: video.value.aspectRatio,
        child: Stack(
          alignment: Alignment.bottomCenter,
          children: [
            GestureDetector(
              onTap: () => setState(() => video.value.isPlaying ? video.pause() : video.play()),
              child: VideoPlayer(video),
            ),
            VideoProgressIndicator(video, allowScrubbing: true, padding: const EdgeInsets.only(top: 16)),
          ],
        ),
      );
    }
    if (!_event.hasSnapshot) {
      return const Padding(
        padding: EdgeInsets.all(24),
        child: Text('Sự kiện này không có hình.', textAlign: TextAlign.center),
      );
    }
    return Image.network(
      '${widget.api.url('api/events/${_event.id}/snapshot.jpg')}',
      headers: widget.api.headers,
      errorBuilder: (_, _, _) => const Padding(padding: EdgeInsets.all(24), child: Text('Không tải được ảnh.')),
    );
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: Text(shortTitle(_event))),
    body: SafeArea(
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 900),
          child: ListView(
            children: [
              _media(),
              Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(clock(_event.time), style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
                    if (_event.video != null) Text('Từ video ${_event.video}', style: const TextStyle(color: mist)),
                    if (_event.ackedBy != null) Text('${_event.ackedBy} đã nhận'),
                    if (_wait?.isActive ?? false) const Text('Đang lưu clip…'),
                    if (_failed) const Text('Không phát được clip.'),
                    const SizedBox(height: 24),
                    const Text('Hệ thống báo có đúng không?', style: TextStyle(fontWeight: FontWeight.w600)),
                    const SizedBox(height: 8),
                    SegmentedButton<bool>(
                      emptySelectionAllowed: true,
                      segments: const [
                        ButtonSegment(value: true, label: Text('Báo đúng')),
                        ButtonSegment(value: false, label: Text('Báo nhầm')),
                      ],
                      selected: {?_event.correct},
                      onSelectionChanged: (choice) {
                        if (choice.isEmpty) return;
                        attempt(context, () async {
                          final saved = await widget.api.review(_event.id, choice.first);
                          if (mounted) setState(() => _event = saved);
                        });
                      },
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'Clip được đánh giá sẽ được giữ lại để cải thiện hệ thống. Clip khác tự xóa sau vài ngày.',
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    ),
  );
}

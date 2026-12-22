import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

import 'api.dart';

/// Cuts a multipart/x-mixed-replace stream into JPEG pictures, using each part's Content-Length.
class MjpegParser {
  Uint8List _rest = Uint8List(0);

  List<Uint8List> add(List<int> chunk) {
    final data = Uint8List(_rest.length + chunk.length)
      ..setAll(0, _rest)
      ..setAll(_rest.length, chunk);
    final pictures = <Uint8List>[];
    var at = 0;
    while (true) {
      final head = _headerEnd(data, at);
      if (head < 0) break;
      final text = latin1.decode(Uint8List.sublistView(data, at, head));
      final match = RegExp(r'content-length:\s*(\d+)', caseSensitive: false).firstMatch(text);
      if (match == null) {
        at = head + 4;
        continue;
      }
      final end = head + 4 + int.parse(match[1]!);
      if (end > data.length) break;
      pictures.add(Uint8List.fromList(Uint8List.sublistView(data, head + 4, end)));
      at = end;
    }
    _rest = Uint8List.fromList(Uint8List.sublistView(data, at));
    return pictures;
  }

  static int _headerEnd(Uint8List d, int from) {
    // Pictures can contain any bytes, so only look at the short header, not through a whole picture.
    final to = d.length - 3 < from + 1024 ? d.length - 3 : from + 1024;
    for (var i = from; i < to; i++) {
      if (d[i] == 13 && d[i + 1] == 10 && d[i + 2] == 13 && d[i + 3] == 10) return i;
    }
    return -1;
  }
}

class LiveView extends StatefulWidget {
  const LiveView({super.key, required this.api});
  final Api api;

  @override
  State<LiveView> createState() => _LiveViewState();
}

class _LiveViewState extends State<LiveView> with WidgetsBindingObserver {
  http.Client? _client;
  StreamSubscription<List<int>>? _sub;
  Timer? _retry;
  Uint8List? _picture;
  DateTime _last = DateTime.now();
  bool _stale = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _open();
    // No picture for 5 seconds: say so, and connect again. An old picture must never look live.
    _retry = Timer.periodic(const Duration(seconds: 1), (_) {
      if (DateTime.now().difference(_last).inSeconds < 5) return;
      setState(() => _stale = true);
      _last = DateTime.now();
      _open();
    });
  }

  @override
  void didUpdateWidget(LiveView old) {
    super.didUpdateWidget(old);
    if (old.api != widget.api) _open();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) _open();
    if (state == AppLifecycleState.paused) _close();
  }

  void _close() {
    _sub?.cancel();
    _client?.close();
    _client = null;
  }

  Future<void> _open() async {
    _close();
    final client = _client = http.Client();
    final parser = MjpegParser();
    try {
      final request = http.Request('GET', widget.api.url('api/live.mjpg'))..headers.addAll(widget.api.headers);
      final res = await client.send(request);
      if (!mounted || client != _client || res.statusCode != 200) return client.close();
      _sub = res.stream.listen(
        (chunk) {
          final pictures = parser.add(chunk);
          if (pictures.isEmpty || !mounted) return;
          setState(() {
            _picture = pictures.last;
            _last = DateTime.now();
            _stale = false;
          });
        },
        onError: (_) {}, // the timer connects again
        cancelOnError: true,
      );
    } on Exception {
      client.close();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _retry?.cancel();
    _close();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final picture = _picture;
    return ColoredBox(
      color: Colors.black,
      child: Stack(
        fit: StackFit.expand,
        children: [
          if (picture != null)
            Opacity(
              opacity: _stale ? 0.35 : 1,
              child: Image.memory(picture, gaplessPlayback: true, fit: BoxFit.contain, semanticLabel: 'Hình trực tiếp'),
            ),
          if (picture == null || _stale)
            Center(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const CircularProgressIndicator(color: Colors.white),
                  const SizedBox(height: 12),
                  Text(
                    picture == null ? 'Đang chờ hình từ camera…' : 'Mất hình, đang kết nối lại…',
                    style: const TextStyle(color: Colors.white),
                  ),
                ],
              ),
            ),
        ],
      ),
    );
  }
}

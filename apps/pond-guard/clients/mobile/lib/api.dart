import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

class ApiError implements Exception {
  ApiError(this.message);
  final String message;
  @override
  String toString() => message;
}

class PondEvent {
  PondEvent.fromJson(Map<String, dynamic> j)
    : id = j['id'] as int,
      type = j['type'] as String,
      urgent = j['level'] == 'urgent',
      time = DateTime.fromMillisecondsSinceEpoch(((j['time'] as num) * 1000).round()),
      objectClass = (j['detail'] as Map<String, dynamic>)['class'] as String?,
      video = (j['detail'] as Map<String, dynamic>)['video'] as String?,
      videoId = (j['detail'] as Map<String, dynamic>)['video_id'] as String?,
      hasSnapshot = j['snapshot'] as bool,
      hasClip = j['clip'] as bool,
      ackedBy = j['acked_by'] as String?,
      correct = j['correct'] as bool?;

  /// Someone may be under water: loud until a person says that everyone is out.
  bool get inWater =>
      const {'person_in_water', 'person_vanished', 'unknown_in_water', 'struggle_in_water'}.contains(type);

  final int id;
  final String type;
  final bool urgent;
  final DateTime time;
  final String? objectClass;
  final String? video; // set when it was found in an uploaded video, not by the camera
  final String? videoId;
  final bool hasSnapshot;
  final bool hasClip;
  final String? ackedBy;
  final bool? correct;
}

class PondStatus {
  PondStatus.fromJson(Map<String, dynamic> j)
    : cameraName = j['camera']['name'] as String,
      cameraState = j['camera']['state'] as String,
      waterFound = j['water_found'] == true,
      cameraProblem = j['camera']['problem'] as String?,
      cameraFps = (j['camera']['fps'] as num).toDouble(),
      width = j['camera']['width'] as int?,
      height = j['camera']['height'] as int?,
      engineOffline = (j['engines'] as Map).values.contains('offline'),
      maintenance = Duration(seconds: j['maintenance_seconds'] as int),
      configError = j['config_error'] as String?,
      alertError = j['alert_error'] as String?,
      latest = j['latest_event'] as int? ?? 0,
      urgent = [for (final e in j['urgent'] as List) PondEvent.fromJson(e as Map<String, dynamic>)];

  final String cameraName;
  final String cameraState;
  final bool waterFound;
  final String? cameraProblem;
  final double cameraFps;
  final int? width;
  final int? height;
  final bool engineOffline;
  final Duration maintenance;
  final String? configError;
  final String? alertError;
  final int latest; // id of the newest event of any kind
  final List<PondEvent> urgent;
}

class VideoEvent {
  VideoEvent.fromJson(Map<String, dynamic> j)
    : type = j['type'] as String,
      urgent = j['level'] == 'urgent',
      at = Duration(milliseconds: ((j['t'] as num) * 1000).round()),
      objectClass = (j['detail'] as Map<String, dynamic>)['class'] as String?;

  final String type;
  final bool urgent;
  final Duration at;
  final String? objectClass;
}

/// An uploaded video and what was found in it.
class PondVideo {
  PondVideo.fromJson(Map<String, dynamic> j)
    : id = j['id'] as String,
      name = j['name'] as String,
      state = j['state'] as String,
      progress = (j['progress'] as num).toDouble(),
      error = j['error'] as String?,
      water = j['water'] as bool?,
      warnings = [for (final w in j['warnings'] as List) w as String],
      events = [for (final e in j['events'] as List) VideoEvent.fromJson(e as Map<String, dynamic>)],
      waterSince = _at(j['in_water'], 'since'),
      waterUntil = _at(j['in_water'], 'now');

  static Duration? _at(Object? j, String key) =>
      j is Map ? Duration(milliseconds: ((j[key] as num) * 1000).round()) : null;

  final String id;
  final String name;
  final String state; // queued, running, done, failed, uploaded (stopped)
  final double progress;
  final String? error;
  final bool? water;
  final List<String> warnings;
  final List<VideoEvent> events;
  final Duration? waterSince;
  final Duration? waterUntil;
  bool get busy => state == 'queued' || state == 'running';
}

class Api {
  Api(String address, this.token, {http.Client? client})
    : base = parseAddress(address),
      _http = client ?? http.Client();

  final Uri base;
  final String token;
  final http.Client _http;

  Map<String, String> get headers => {'Authorization': 'Bearer $token'};
  Uri url(String path) => base.resolve(path);

  /// Accepts "192.168.1.20", "192.168.1.20:8320" and full http addresses.
  static Uri parseAddress(String text) {
    var value = text.trim();
    if (!value.contains('://')) value = 'http://$value';
    final uri = Uri.tryParse(value);
    if (uri == null || uri.host.isEmpty || !{'http', 'https'}.contains(uri.scheme)) {
      throw ApiError('Địa chỉ không đúng. Ví dụ: 192.168.1.20:8320');
    }
    final plain = uri.scheme == 'http' && !uri.hasPort;
    return Uri(scheme: uri.scheme, host: uri.host, port: plain ? 8320 : uri.port, path: '/');
  }

  Future<dynamic> _call(String method, String path, [Object? body]) async {
    final request = http.Request(method, url(path))..headers.addAll(headers);
    if (body != null) {
      request.headers['Content-Type'] = 'application/json';
      request.body = jsonEncode(body);
    }
    final http.Response res;
    try {
      res = await http.Response.fromStream(await _http.send(request)).timeout(const Duration(seconds: 6));
    } on Exception {
      throw ApiError('Không kết nối được tới máy chủ. Kiểm tra địa chỉ và Wi-Fi.');
    }
    if (res.statusCode == 401) throw ApiError('Token không đúng. Xem lại token hiện khi chạy máy chủ.');
    dynamic data;
    try {
      data = jsonDecode(utf8.decode(res.bodyBytes));
    } on FormatException {
      throw ApiError('Địa chỉ này không phải máy chủ Pond Guard.');
    }
    if (res.statusCode != 200) throw ApiError('Máy chủ báo lỗi: ${data is Map ? data['error'] : res.statusCode}');
    return data;
  }

  Future<PondStatus> status() async => PondStatus.fromJson(await _call('GET', 'api/status'));

  Future<List<PondEvent>> events({int? before}) async => [
    for (final e in await _call('GET', 'api/events?limit=30${before == null ? '' : '&before=$before'}'))
      PondEvent.fromJson(e),
  ];

  Future<PondEvent> ack(int id, String name) async =>
      PondEvent.fromJson(await _call('POST', 'api/events/$id/ack', {'name': name}));

  Future<PondEvent> review(int id, bool correct) async =>
      PondEvent.fromJson(await _call('POST', 'api/events/$id/review', {'correct': correct}));

  Future<List<PondVideo>> videos() async => [for (final v in await _call('GET', 'api/videos')) PondVideo.fromJson(v)];
  Future<PondVideo> video(String id) async => PondVideo.fromJson(await _call('GET', 'api/videos/$id'));
  Future<void> analyze(String id) => _call('POST', 'api/videos/$id/analyze');
  Future<void> cancel(String id) => _call('POST', 'api/videos/$id/cancel');
  Future<void> deleteVideo(String id) => _call('DELETE', 'api/videos/$id');

  /// A picture, or null when there is none (yet).
  Future<Uint8List?> picture(String path) async {
    try {
      final res = await _http.get(url(path), headers: headers).timeout(const Duration(seconds: 6));
      return res.statusCode == 200 ? res.bodyBytes : null;
    } on Exception {
      return null;
    }
  }

  /// Sends a video file; analysis starts by itself. `onShare` gets the share that was sent.
  Future<PondVideo> upload(String name, Stream<List<int>> data, int size, void Function(double) onShare) async {
    final request = http.StreamedRequest('POST', url('api/videos').replace(queryParameters: {'name': name}))
      ..headers.addAll(headers)
      ..headers['Content-Type'] = 'application/octet-stream'
      ..contentLength = size;
    var sent = 0;
    final feed = request.sink.addStream(
      data.map((part) {
        sent += part.length;
        onShare(size == 0 ? 1 : sent / size);
        return part;
      }),
    );
    feed.then((_) => request.sink.close(), onError: (_) => request.sink.close());
    try {
      final res = await http.Response.fromStream(await _http.send(request));
      final body = jsonDecode(utf8.decode(res.bodyBytes));
      if (res.statusCode == 201) return PondVideo.fromJson(body as Map<String, dynamic>);
      if (res.statusCode == 413) throw ApiError('Video quá lớn. Tăng uploads.max_mb trong config.json.');
      throw ApiError(body is Map ? '${body['error']}' : 'Máy chủ báo lỗi: ${res.statusCode}');
    } on ApiError {
      rethrow;
    } on Exception {
      throw ApiError('Tải lên không thành công. Giữ app mở và ở gần Wi-Fi rồi thử lại.');
    }
  }

  Future<void> maintenance(int minutes) => _call('POST', 'api/maintenance', {'minutes': minutes});
  Future<void> testAlert() => _call('POST', 'api/test-alert');

  void close() => _http.close();
}

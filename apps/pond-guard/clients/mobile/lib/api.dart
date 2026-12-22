import 'dart:async';
import 'dart:convert';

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
      hasSnapshot = j['snapshot'] as bool,
      hasClip = j['clip'] as bool,
      ackedBy = j['acked_by'] as String?,
      correct = j['correct'] as bool?;

  final int id;
  final String type;
  final bool urgent;
  final DateTime time;
  final String? objectClass;
  final bool hasSnapshot;
  final bool hasClip;
  final String? ackedBy;
  final bool? correct;
}

class PondStatus {
  PondStatus.fromJson(Map<String, dynamic> j)
    : cameraName = j['camera']['name'] as String,
      cameraState = j['camera']['state'] as String,
      cameraProblem = j['camera']['problem'] as String?,
      cameraFps = (j['camera']['fps'] as num).toDouble(),
      width = j['camera']['width'] as int?,
      height = j['camera']['height'] as int?,
      engineOffline = (j['engines'] as Map).values.contains('offline'),
      maintenance = Duration(seconds: j['maintenance_seconds'] as int),
      configError = j['config_error'] as String?,
      alertError = j['alert_error'] as String?,
      urgent = [for (final e in j['urgent'] as List) PondEvent.fromJson(e as Map<String, dynamic>)];

  final String cameraName;
  final String cameraState;
  final String? cameraProblem;
  final double cameraFps;
  final int? width;
  final int? height;
  final bool engineOffline;
  final Duration maintenance;
  final String? configError;
  final String? alertError;
  final List<PondEvent> urgent;
}

/// Points are [x, y] from 0 to 1, measured from the top left of the picture.
typedef Zones = Map<String, List<List<double>>>;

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

  Future<void> maintenance(int minutes) => _call('POST', 'api/maintenance', {'minutes': minutes});
  Future<void> testAlert() => _call('POST', 'api/test-alert');

  static Zones _zones(dynamic data) => {
    for (final e in (data as Map<String, dynamic>).entries)
      e.key: [
        for (final p in e.value as List) [(p[0] as num).toDouble(), (p[1] as num).toDouble()],
      ],
  };
  Future<Zones> zones() async => _zones(await _call('GET', 'api/zones'));
  Future<Zones> saveZones(Zones zones) async => _zones(await _call('PUT', 'api/zones', zones));

  void close() => _http.close();
}

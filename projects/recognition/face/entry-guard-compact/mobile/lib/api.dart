import 'dart:convert';

import 'package:http/http.dart' as http;

class ApiException implements Exception {
  ApiException(this.status, this.message);
  final int status;
  final String message;

  @override
  String toString() => message;
}

/// Client for the Solavis cloud, customer side (solavis/api/).
class Api {
  Api(String server) : base = server.trim().replaceAll(RegExp(r'/+$'), '');

  static const _timeout = Duration(seconds: 10);

  final String base;
  String _token = '';

  /// Headers for authenticated requests, including snapshot images.
  Map<String, String> get headers => {
    if (_token.isNotEmpty) 'authorization': 'Bearer $_token',
  };

  String snapUrl(String name) => '$base/api/snap/$name';

  Future<void> login(String email, String password) async {
    final user =
        await _post('/api/auth/login', {
              'email': email,
              'password': password,
              'client': 'mobile',
            })
            as Map;
    if (user['role'] == 'staff') {
      throw ApiException(403, 'Staff accounts use the web ERP, not this app');
    }
    if (user['must_change_pw'] == true) {
      throw ApiException(403, 'Change your password on the web first');
    }
    _token = user['token'] as String;
  }

  Future<List<Map<String, dynamic>>> events() => _list('/api/events?limit=100');

  Future<List<Map<String, dynamic>>> alerts() => _list('/api/alerts?limit=100');

  Future<void> acknowledge(int alertId) =>
      _post('/api/alerts/$alertId/ack', {});

  Future<List<Map<String, dynamic>>> _list(String path) async {
    final res = await http
        .get(Uri.parse('$base$path'), headers: headers)
        .timeout(_timeout);
    return (_decode(res) as List).cast<Map<String, dynamic>>();
  }

  Future<dynamic> _post(String path, Map<String, String> body) async => _decode(
    await http
        .post(
          Uri.parse('$base$path'),
          headers: {...headers, 'content-type': 'application/json'},
          body: jsonEncode(body),
        )
        .timeout(_timeout),
  );

  dynamic _decode(http.Response res) {
    final body = jsonDecode(utf8.decode(res.bodyBytes));
    if (res.statusCode >= 400) {
      throw ApiException(res.statusCode, '${(body as Map)['detail']}');
    }
    return body;
  }
}

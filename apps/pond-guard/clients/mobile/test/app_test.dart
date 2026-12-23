import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:pond_guard/api.dart';
import 'package:pond_guard/app_state.dart';
import 'package:pond_guard/live_view.dart';
import 'package:pond_guard/pages/alarm_page.dart';

Map<String, dynamic> event({String? ackedBy}) => {
  'id': 7, 'type': 'person_in_water', 'level': 'urgent', 'time': 1700000000.5, 'detail': <String, dynamic>{},
  'snapshot': false, 'clip': false, 'acked_by': ackedBy, 'acked_at': null, 'correct': null, //
};

Map<String, dynamic> status(List<Object> urgent, {int latest = 0}) => {
  'latest_event': latest,
  'water_found': true,
  'camera': {'name': 'Ao', 'state': 'online', 'message': '', 'problem': null, 'fps': 25, 'width': 1280, 'height': 720},
  'engines': {'pose': 'ok', 'objects': 'ok'},
  'maintenance_seconds': 0, 'config_error': null, 'alert_error': null, 'urgent': urgent, //
};

http.Response json(Object data) =>
    http.Response.bytes(utf8.encode(jsonEncode(data)), 200, headers: {'content-type': 'application/json'});

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('addresses', () {
    expect('${Api.parseAddress('192.168.1.20')}', 'http://192.168.1.20:8320/');
    expect('${Api.parseAddress(' 10.0.0.2:9000 ')}', 'http://10.0.0.2:9000/');
    expect('${Api.parseAddress('https://pond.example/x')}', 'https://pond.example/');
    expect(() => Api.parseAddress('ftp://x'), throwsA(isA<ApiError>()));
  });

  test('mjpeg pictures survive any cut, even with header bytes inside', () {
    final a = [255, 216, 13, 10, 13, 10, 1, 2], b = List.generate(3000, (i) => i % 256);
    List<int> part(List<int> d) => [
      ...ascii.encode('--frame\r\nContent-Type: image/jpeg\r\nContent-Length: ${d.length}\r\n\r\n'),
      ...d,
      13,
      10,
    ];
    final stream = [...part(a), 13, 10, ...part(b), ...part(a)];
    for (final step in [1, 7, 1000, stream.length]) {
      final parser = MjpegParser(), out = <List<int>>[];
      for (var i = 0; i < stream.length; i += step) {
        out.addAll(parser.add(stream.sublist(i, i + step > stream.length ? stream.length : i + step)));
      }
      expect(out, [a, b, a], reason: 'step $step');
    }
  });

  test('wrong token is explained', () async {
    final api = Api('x', 'bad', client: MockClient((_) async => http.Response('{}', 401)));
    expect(api.status(), throwsA(isA<ApiError>().having((e) => e.message, 'message', contains('Token'))));
  });

  testWidgets('a new fish event becomes a notice for a while, old ones do not', (tester) async {
    var latest = 4;
    Map<String, dynamic> fish(int id) => {...event(), 'id': id, 'type': 'fish_out', 'level': 'normal'};
    final state = AppState()
      ..api = Api(
        'x',
        't',
        client: MockClient(
          (r) async => json(r.url.path == '/api/events' ? [fish(5), fish(4)] : status([], latest: latest)),
        ),
      );
    await state.refresh();
    expect(state.notices, isEmpty);
    latest = 5;
    await state.refresh();
    await state.refresh();
    expect([for (final e in state.notices) e.id], [5]);
    await tester.pump(const Duration(seconds: 16));
    expect(state.notices, isEmpty);
  });

  test('a video is sent whole, with its name and progress', () async {
    late http.Request got;
    final shares = <double>[];
    final api = Api(
      'x',
      't',
      client: MockClient((r) async {
        got = r;
        return http.Response(
          jsonEncode({
            'id': 'a', 'name': 'ao.mov', 'state': 'queued', 'progress': 0, 'error': null, 'water': null, //
            'warnings': <String>[], 'events': <Object>[], 'in_water': null, //
          }),
          201,
        );
      }),
    );
    final parts = Stream.fromIterable([
      [1, 2],
      [3, 4],
    ]);
    final video = await api.upload('ao cá.mov', parts, 4, shares.add);
    expect(video.busy, isTrue);
    expect(got.bodyBytes, [1, 2, 3, 4]);
    expect(got.url.queryParameters['name'], 'ao cá.mov');
    expect(shares, [0.5, 1]);
  });

  testWidgets('someone in the water: no mute, two presses, sent with the name', (tester) async {
    tester.platformDispatcher.accessibilityFeaturesTestValue = const FakeAccessibilityFeatures(disableAnimations: true);
    addTearDown(tester.platformDispatcher.clearAccessibilityFeaturesTestValue);
    Object? sent;
    final answered = <String>[];
    var urgent = <Object>[
      event(),
      {...event(), 'id': 6},
    ];
    final state = AppState()
      ..name = 'Lộc'
      ..status = PondStatus.fromJson(status(urgent))
      ..api = Api(
        'x',
        't',
        client: MockClient((r) async {
          if (r.url.path.endsWith('/ack')) {
            sent = jsonDecode(r.body);
            answered.add(r.url.path);
            urgent = [];
            return json(event(ackedBy: 'Lộc'));
          }
          if (r.url.path.endsWith('.jpg')) return http.Response('', 404);
          if (r.url.path == '/api/events') return json([]);
          return json(status(urgent));
        }),
      );
    await tester.pumpWidget(
      MaterialApp(
        home: ListenableBuilder(
          listenable: state,
          builder: (_, _) => state.urgent.isEmpty ? const Text('yên') : AlarmPage(state: state),
        ),
      ),
    );
    expect(find.text('Có người rơi xuống ao'), findsOneWidget);
    expect(find.text('Tắt tiếng'), findsNothing);
    await tester.tap(find.text('Đã đưa lên bờ an toàn'));
    await tester.pump();
    expect(sent, isNull);
    await tester.tap(find.text('Chắc chắn? Bấm lần nữa'));
    await tester.pumpAndSettle();
    expect(sent, {'name': 'Lộc'});
    expect(answered, ['/api/events/7/ack', '/api/events/6/ack']); // the same emergency, answered once
    expect(find.text('yên'), findsOneWidget);
  });
}

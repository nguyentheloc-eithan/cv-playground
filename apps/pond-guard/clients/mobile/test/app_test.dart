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

Map<String, dynamic> status(List<Object> urgent) => {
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

  testWidgets('someone in the water: no mute, two presses, sent with the name', (tester) async {
    Object? sent;
    var urgent = <Object>[event()];
    final state = AppState()
      ..name = 'Lộc'
      ..status = PondStatus.fromJson(status(urgent))
      ..api = Api(
        'x',
        't',
        client: MockClient((r) async {
          if (r.url.path == '/api/events/7/ack') {
            sent = jsonDecode(r.body);
            urgent = [];
            return json(event(ackedBy: 'Lộc'));
          }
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
    await tester.tap(find.text('Mọi người đã lên bờ? Bấm lần nữa'));
    await tester.pumpAndSettle();
    expect(sent, {'name': 'Lộc'});
    expect(find.text('yên'), findsOneWidget);
  });
}

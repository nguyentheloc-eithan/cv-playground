import 'dart:math' as math;

import '../text.dart';
import 'models.dart';

/// An invented home, so that every screen can be used before the real devices are connected.
class DemoHome {
  DemoHome(this.now);
  final DateTime now;

  DateTime ago(int minutes) => now.subtract(Duration(minutes: minutes));

  /// The last 24 hours of a temperature that is highest at three in the afternoon.
  List<double> _day(double middle, double swing) {
    final random = math.Random(1);
    return [for (var h = now.hour - 23; h <= now.hour; h++) middle + swing * math.sin((h - 9) / 24 * 2 * math.pi) + (random.nextDouble() - .5) * swing * .3];
  }

  late final _heat = _day(27.5, 1.8);

  late final devices = <Device>[
    const Device(id: 'light-ceiling', name: Tx('Đèn trần', 'Ceiling light'), kind: Kind.light, on: true, level: .8, watts: 36),
    const Device(id: 'ac', name: Tx('Điều hòa', 'Air conditioner'), kind: Kind.climate, on: true, target: 26, watts: 780),
    const Device(id: 'curtain', name: Tx('Rèm cửa', 'Curtain'), kind: Kind.curtain, maker: 'Aqara', link: 'Zigbee', on: true, level: .6),
    Device(
      id: 'temperature',
      name: const Tx('Nhiệt độ', 'Temperature'),
      kind: Kind.sensor,
      value: _heat.last,
      unit: '°C',
      history: _heat,
    ),
    const Device(id: 'front-door', name: Tx('Khóa cửa chính', 'Front door lock'), kind: Kind.lock),
    const Device(id: 'light-kitchen', name: Tx('Đèn bếp', 'Kitchen light'), kind: Kind.light, on: true, level: 1, watts: 24),
    const Device(id: 'heater', name: Tx('Bình nóng lạnh', 'Water heater'), kind: Kind.relay, on: true, watts: 2500),
    Device(
      id: 'gas',
      name: const Tx('Khí gas', 'Gas'),
      kind: Kind.sensor,
      value: 0,
      unit: 'ppm',
      online: false,
      lastSeen: ago(134),
    ),
    const Device(id: 'light-desk', name: Tx('Đèn bàn', 'Desk light'), kind: Kind.light, on: true, level: 1, watts: 12),
    const Device(id: 'garden-pump', name: Tx('Bơm tưới cây', 'Garden pump'), kind: Kind.relay, watts: 370),
    const Device(id: 'light-gate', name: Tx('Đèn cổng', 'Gate light'), kind: Kind.light, watts: 15),
    const Device(id: 'pond-pump', name: Tx('Bơm hồ cá', 'Pond pump'), kind: Kind.plug, on: true, watts: 60),
    const Device(id: 'cam-gate', name: Tx('Camera cổng', 'Gate camera'), kind: Kind.camera, on: true, link: 'ONVIF', maker: 'Hikvision', watts: 8),
    const Device(id: 'cam-pond', name: Tx('Camera hồ cá', 'Pond camera'), kind: Kind.camera, on: true, link: 'RTSP', watts: 8),
    const Device(id: 'cam-indoor', name: Tx('Camera trong nhà', 'Indoor camera'), kind: Kind.camera, on: true, link: 'RTSP', watts: 6),
  ];

  static const scenes = [
    Scene('home', Tx('Về nhà', 'I am home'), SceneIcon.home, [
      Act('light-gate', on: true),
      Act('light-ceiling', on: true, level: .8),
      Act('ac', on: true, target: 26),
      Act('curtain', on: true, level: 1),
    ]),
    Scene('away', Tx('Ra khỏi nhà', 'Leaving'), SceneIcon.away, [
      Act('light-ceiling', on: false),
      Act('ac', on: false),
      Act('light-kitchen', on: false),
      Act('heater', on: false),
      Act('light-desk', on: false),
      Act('front-door', on: false),
    ]),
    Scene('sleep', Tx('Đi ngủ', 'Good night'), SceneIcon.sleep, [
      Act('light-ceiling', on: false),
      Act('ac', on: false),
      Act('curtain', on: false),
      Act('light-kitchen', on: false),
      Act('heater', on: false),
      Act('light-desk', on: false),
      Act('light-gate', on: true, level: .5),
      Act('front-door', on: false),
    ]),
    Scene('movie', Tx('Xem phim', 'Movie'), SceneIcon.movie, [
      Act('light-ceiling', on: false),
      Act('curtain', on: false),
    ]),
  ];

  static const rules = [
    Rule(id: 'r1', trigger: Trigger.at(18 * 60), act: Act('light-gate', on: true)),
    Rule(id: 'r2', trigger: Trigger.when('cam-gate', Tx('thấy người', 'sees a person')), act: Act('light-gate', on: true)),
    Rule(id: 'r3', trigger: Trigger.at(22 * 60 + 30), scene: 'sleep'),
    Rule(id: 'r4', trigger: Trigger.at(6 * 60), act: Act('garden-pump', on: true), on: false),
  ];

  late final events = <HomeEvent>[
    HomeEvent(
      id: 'e1',
      time: ago(134),
      level: Level.warning,
      title: const Tx('Cảm biến gas mất kết nối', 'Gas sensor is offline'),
      detail: const Tx('Khí gas đang không được canh. Kiểm tra pin hoặc nguồn điện của cảm biến.', 'Nothing is watching for gas. Check the battery or power of the sensor.'),
      device: 'gas',
    ),
    HomeEvent(
      id: 'e2',
      time: ago(47),
      level: Level.info,
      title: const Tx('Có người ở cổng', 'Someone at the gate'),
      detail: const Tx('Camera cổng thấy một người trong 20 giây.', 'The gate camera saw one person for 20 seconds.'),
      device: 'cam-gate',
    ),
    HomeEvent(
      id: 'e3',
      time: ago(182),
      level: Level.info,
      title: const Tx('Cửa chính đã khóa', 'Front door locked'),
      detail: const Tx('Khóa từ điện thoại.', 'Locked from a phone.'),
      device: 'front-door',
    ),
  ];

  /// What each camera noticed today.
  late final sightings = <String, List<Sighting>>{
    'cam-gate': [Sighting(ago(47), Seen.person), Sighting(ago(168), Seen.vehicle), Sighting(ago(251), Seen.person), Sighting(ago(402), Seen.motion)],
    'cam-pond': [Sighting(ago(75), Seen.animal), Sighting(ago(320), Seen.person)],
    'cam-indoor': [Sighting(ago(12), Seen.person), Sighting(ago(205), Seen.person)],
  };

  static const groups = [
    Group('lights', Tx('Tất cả đèn', 'All lights'), {'light-ceiling', 'light-kitchen', 'light-desk', 'light-gate'}),
  ];

  static const users = [User(id: 'me', name: Tx('Bạn', 'You'), role: Role.admin, owner: true)];
}

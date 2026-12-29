import 'dart:math' as math;

import '../text.dart';
import 'models.dart';

/// An invented home, so that every screen can be used before the real devices are connected.
class DemoHome {
  DemoHome(this.now);
  final DateTime now;

  DateTime ago(int minutes) => now.subtract(Duration(minutes: minutes));

  /// The last 24 hours of a temperature that is highest at three in the afternoon.
  List<double> _day(double middle, double swing, {int seed = 1}) {
    final random = math.Random(seed);
    return [for (var h = now.hour - 23; h <= now.hour; h++) middle + swing * math.sin((h - 9) / 24 * 2 * math.pi) + (random.nextDouble() - .5) * swing * .3];
  }

  late final _living = _day(27.5, 1.8), _parents = _day(28, 1.5, seed: 4);

  static const rooms = [
    Room('living', Tx('Phòng khách', 'Living room')),
    Room('kitchen', Tx('Bếp', 'Kitchen')),
    Room('parents', Tx('Ông bà', 'Grandparents')),
    Room('kids', Tx('Các con', 'Children')),
    Room('altar', Tx('Phòng thờ', 'Altar room')),
    Room('yard', Tx('Sân', 'Yard')),
    Room('terrace', Tx('Sân thượng', 'Terrace')),
  ];

  late final devices = <Device>[
    const Device(id: 'living-light', name: Tx('Đèn trần', 'Ceiling light'), kind: Kind.light, room: 'living', on: true, level: .8, watts: 36),
    const Device(id: 'living-lamp', name: Tx('Đèn đứng', 'Floor lamp'), kind: Kind.light, room: 'living', maker: 'Yeelight', level: .4, watts: 9),
    const Device(id: 'living-ac', name: Tx('Điều hòa', 'Air conditioner'), kind: Kind.climate, room: 'living', on: true, target: 26, watts: 780),
    const Device(id: 'living-curtain', name: Tx('Rèm cửa', 'Curtain'), kind: Kind.curtain, room: 'living', maker: 'Aqara', link: 'Zigbee', on: true, level: .6),
    Device(
      id: 'living-climate',
      name: const Tx('Nhiệt độ phòng', 'Room temperature'),
      kind: Kind.sensor,
      room: 'living',
      value: _living.last,
      unit: '°C',
      history: _living,
    ),
    const Device(id: 'front-door', name: Tx('Khóa cửa chính', 'Front door lock'), kind: Kind.lock, room: 'living'),
    const Device(id: 'kitchen-light', name: Tx('Đèn bếp', 'Kitchen light'), kind: Kind.light, room: 'kitchen', on: true, level: 1, watts: 24),
    const Device(id: 'kitchen-hood', name: Tx('Máy hút mùi', 'Cooker hood'), kind: Kind.relay, room: 'kitchen', watts: 180),
    const Device(id: 'heater', name: Tx('Bình nóng lạnh', 'Water heater'), kind: Kind.relay, room: 'kitchen', on: true, watts: 2500),
    Device(
      id: 'kitchen-gas',
      name: const Tx('Khí gas', 'Gas'),
      kind: Kind.sensor,
      room: 'kitchen',
      value: 0,
      unit: 'ppm',
      online: false,
      lastSeen: ago(134),
    ),
    const Device(id: 'parents-light', name: Tx('Đèn ngủ', 'Bedside light'), kind: Kind.light, room: 'parents', level: .3, watts: 7),
    const Device(id: 'parents-ac', name: Tx('Điều hòa', 'Air conditioner'), kind: Kind.climate, room: 'parents', target: 27, watts: 650),
    Device(
      id: 'parents-climate',
      name: const Tx('Nhiệt độ phòng', 'Room temperature'),
      kind: Kind.sensor,
      room: 'parents',
      value: _parents.last,
      unit: '°C',
      history: _parents,
    ),
    const Device(id: 'kids-light', name: Tx('Đèn học', 'Desk light'), kind: Kind.light, room: 'kids', on: true, level: 1, watts: 12),
    const Device(id: 'kids-plug', name: Tx('Ổ cắm bàn học', 'Desk plug'), kind: Kind.plug, room: 'kids', maker: 'TP-Link', watts: 45),
    const Device(id: 'altar-light', name: Tx('Đèn thờ', 'Altar light'), kind: Kind.light, room: 'altar', on: true, level: .5, watts: 5),
    const Device(id: 'terrace-pump', name: Tx('Bơm tưới cây', 'Garden pump'), kind: Kind.relay, room: 'terrace', watts: 370),
    const Device(id: 'yard-light', name: Tx('Đèn cổng', 'Gate light'), kind: Kind.light, room: 'yard', watts: 15),
    const Device(id: 'pond-pump', name: Tx('Bơm hồ cá', 'Pond pump'), kind: Kind.plug, room: 'yard', on: true, watts: 60),
    const Device(id: 'cam-gate', name: Tx('Camera cổng', 'Gate camera'), kind: Kind.camera, room: 'yard', on: true, link: 'ONVIF', maker: 'Hikvision', watts: 8),
    const Device(id: 'cam-pond', name: Tx('Camera hồ cá', 'Pond camera'), kind: Kind.camera, room: 'yard', on: true, link: 'RTSP', watts: 8),
    const Device(id: 'cam-living', name: Tx('Camera phòng khách', 'Living room camera'), kind: Kind.camera, room: 'living', on: true, link: 'RTSP', watts: 6),
  ];

  static const scenes = [
    Scene('home', Tx('Về nhà', 'I am home'), SceneIcon.home, [
      Act('yard-light', on: true),
      Act('living-light', on: true, level: .8),
      Act('living-ac', on: true, target: 26),
      Act('living-curtain', on: true, level: 1),
    ]),
    Scene('away', Tx('Ra khỏi nhà', 'Leaving'), SceneIcon.away, [
      Act('living-light', on: false),
      Act('living-lamp', on: false),
      Act('living-ac', on: false),
      Act('kitchen-light', on: false),
      Act('kitchen-hood', on: false),
      Act('heater', on: false),
      Act('kids-light', on: false),
      Act('kids-plug', on: false),
      Act('parents-light', on: false),
      Act('parents-ac', on: false),
      Act('front-door', on: false),
    ]),
    Scene('sleep', Tx('Đi ngủ', 'Good night'), SceneIcon.sleep, [
      Act('living-light', on: false),
      Act('living-lamp', on: false),
      Act('living-ac', on: false),
      Act('living-curtain', on: false),
      Act('kitchen-light', on: false),
      Act('heater', on: false),
      Act('kids-light', on: false),
      Act('parents-light', on: true, level: .1),
      Act('yard-light', on: true, level: .5),
      Act('front-door', on: false),
    ]),
    Scene('movie', Tx('Xem phim', 'Movie'), SceneIcon.movie, [
      Act('living-light', on: false),
      Act('living-lamp', on: true, level: .2),
      Act('living-curtain', on: false),
    ]),
  ];

  static const rules = [
    Rule(id: 'r1', trigger: Trigger.at(18 * 60), act: Act('yard-light', on: true)),
    Rule(id: 'r2', trigger: Trigger.when('cam-gate', Tx('thấy người', 'sees a person')), act: Act('yard-light', on: true)),
    Rule(id: 'r3', trigger: Trigger.at(22 * 60 + 30), scene: 'sleep'),
    Rule(id: 'r4', trigger: Trigger.at(6 * 60), act: Act('terrace-pump', on: true), on: false),
  ];

  late final events = <HomeEvent>[
    HomeEvent(
      id: 'e1',
      time: ago(134),
      level: Level.warning,
      title: const Tx('Cảm biến gas mất kết nối', 'Gas sensor is offline'),
      detail: const Tx('Bếp đang không được canh khí gas. Kiểm tra pin hoặc nguồn điện của cảm biến.', 'Nothing is watching for gas in the kitchen. Check the battery or power of the sensor.'),
      device: 'kitchen-gas',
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
    'cam-living': [Sighting(ago(12), Seen.person), Sighting(ago(205), Seen.person)],
  };

  static const members = [
    Member(Tx('Bạn', 'You'), Tx('Chủ nhà, toàn quyền', 'Owner, full control'), home: true),
    Member(Tx('Ông bà', 'Grandparents'), Tx('Bật tắt thiết bị, xem camera cổng', 'Use devices, see the gate camera'), home: true),
    Member(Tx('Các con', 'Children'), Tx('Chỉ dùng phòng mình', 'Only their own room'), home: true),
  ];

}

import '../text.dart';

/// `hub` is the name of this kind in Device Hub (config/platform.yaml), used to work out what devices can do together.
enum Kind {
  light(Tx('Đèn', 'Light'), 'light'),
  relay(Tx('Công tắc', 'Switch'), 'switch'),
  plug(Tx('Ổ cắm', 'Plug'), 'switch'),
  climate(Tx('Điều hòa', 'Air conditioner'), 'climate'),
  curtain(Tx('Rèm', 'Curtain'), 'motor'),
  lock(Tx('Khóa cửa', 'Door lock'), 'lock'),
  sensor(Tx('Cảm biến', 'Sensor'), 'sensor'),
  meter(Tx('Đồng hồ điện', 'Power meter'), 'meter'),
  camera(Tx('Camera', 'Camera'), 'camera');

  const Kind(this.title, this.hub);
  final Tx title;
  final String hub;
}

enum CoolMode { cool, dry, fan }

/// Devices a person put together, switched as one.
class Group {
  const Group(this.id, this.name, this.devices);
  final String id;
  final Tx name;
  final Set<String> devices;
}

class Device {
  const Device({
    required this.id,
    required this.name,
    required this.kind,
    this.maker,
    this.link = 'Wi-Fi',
    this.on = false,
    this.level = 1,
    this.warmth = .7,
    this.target = 26,
    this.mode = CoolMode.cool,
    this.value,
    this.unit = '',
    this.watts = 0,
    this.online = true,
    this.lastSeen,
    this.history = const [],
  });

  final String id;
  final Tx name;
  final Kind kind;

  /// The brand of a device from another maker; null for our own devices.
  final String? maker;
  final String link;

  /// On, open (curtain) or unlocked (lock).
  final bool on;

  /// Brightness of a light or how far a curtain is open, 0 to 1.
  final double level;

  /// Colour of a light, from cool white (0) to candle light (1).
  final double warmth;
  final int target;
  final CoolMode mode;

  /// What a sensor or meter measures.
  final double? value;
  final String unit;

  /// Power used while it is on.
  final double watts;
  final bool online;
  final DateTime? lastSeen;

  /// One value per hour, the newest last.
  final List<double> history;

  bool get canSwitch => const {Kind.light, Kind.relay, Kind.plug, Kind.climate, Kind.curtain}.contains(kind);

  Device copyWith({Tx? name, bool? on, double? level, double? warmth, int? target, CoolMode? mode}) => Device(
    id: id,
    name: name ?? this.name,
    kind: kind,
    maker: maker,
    link: link,
    on: on ?? this.on,
    level: level ?? this.level,
    warmth: warmth ?? this.warmth,
    target: target ?? this.target,
    mode: mode ?? this.mode,
    value: value,
    unit: unit,
    watts: watts,
    online: online,
    lastSeen: lastSeen,
    history: history,
  );
}

/// What a scene or a rule does to one device.
class Act {
  const Act(this.device, {this.on, this.level, this.target});
  final String device;
  final bool? on;
  final double? level;
  final int? target;
}

class Scene {
  const Scene(this.id, this.name, this.icon, this.acts);
  final String id;
  final Tx name;
  final SceneIcon icon;
  final List<Act> acts;
}

enum SceneIcon { home, away, sleep, movie, custom }

/// What starts a rule: a time of day, or something a device notices.
class Trigger {
  const Trigger.at(this.minutes) : device = null, event = null;
  const Trigger.when(String this.device, Tx this.event) : minutes = null;
  final int? minutes;
  final String? device;
  final Tx? event;
}

class Rule {
  const Rule({required this.id, required this.trigger, this.scene, this.act, this.on = true});
  final String id;
  final Trigger trigger;
  final String? scene;
  final Act? act;
  final bool on;
  Rule copyWith({bool? on}) => Rule(id: id, trigger: trigger, scene: scene, act: act, on: on ?? this.on);
}

enum Level { info, warning, urgent }

class HomeEvent {
  const HomeEvent({required this.id, required this.time, required this.level, required this.title, required this.detail, this.device, this.done = false});
  final String id;
  final DateTime time;
  final Level level;
  final Tx title, detail;
  final String? device;

  /// An urgent event stays on the first page until a person says it is dealt with.
  final bool done;
  HomeEvent finished() => HomeEvent(id: id, time: time, level: level, title: title, detail: detail, device: device, done: true);
}

enum Seen { person, vehicle, animal, motion }

class Sighting {
  const Sighting(this.time, this.what);
  final DateTime time;
  final Seen what;
}

enum Role {
  admin(Tx('Quản trị', 'Admin'), Tx('Điều khiển, thêm thiết bị và người dùng', 'Control, add devices and users')),
  control(Tx('Điều khiển', 'Control'), Tx('Bật tắt và chỉnh thiết bị', 'Switch and adjust devices')),
  view(Tx('Chỉ xem', 'View only'), Tx('Xem trạng thái, không điều khiển', 'See the state, no control'));

  const Role(this.title, this.detail);
  final Tx title, detail;
}

class User {
  const User({required this.id, required this.name, required this.role, this.owner = false});
  final String id;
  final Tx name;
  final Role role;

  /// The owner is always an admin and cannot be removed.
  final bool owner;
}

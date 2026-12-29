import 'dart:async';

import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../text.dart';
import 'demo.dart';
import 'models.dart';

/// The way to the real devices. The app only talks to a home through this, so a real one replaces [DemoLink] and no screen changes.
abstract interface class HomeLink {
  /// Completes when the device has done it. Throws when it has not.
  Future<void> send(Device wanted);
}

class DemoLink implements HomeLink {
  const DemoLink([this.delay = const Duration(milliseconds: 250)]);
  final Duration delay;
  @override
  Future<void> send(Device wanted) async {
    await Future<void>.delayed(delay);
    if (!wanted.online) throw StateError('offline');
  }
}

class HomeStore extends ChangeNotifier {
  HomeStore({this.link = const DemoLink(), DateTime Function()? now, this.prefs, this.stepPause = const Duration(milliseconds: 90)}) : now = now ?? DateTime.now {
    final demo = DemoHome(this.now());
    _devices = {for (final d in demo.devices) d.id: d};
    events = demo.events;
    sightings = demo.sightings;
    easy = prefs?.getBool('easy') ?? false;
    theme = ThemeMode.values.asNameMap()[prefs?.getString('theme')] ?? ThemeMode.system;
  }

  final HomeLink link;
  final DateTime Function() now;
  final SharedPreferences? prefs;
  final Duration stepPause;

  List<Group> groups = [...DemoHome.groups];
  List<User> users = [...DemoHome.users];
  final scenes = [...DemoHome.scenes];
  late Map<String, Device> _devices;
  late List<HomeEvent> events;
  late Map<String, List<Sighting>> sightings;
  List<Rule> rules = [...DemoHome.rules];
  final _busy = <String, int>{};

  /// Set when a device did not do what it was asked; the page shows it once.
  final problem = ValueNotifier<String?>(null);

  late bool easy;
  late ThemeMode theme;

  List<Device> get devices => [..._devices.values];
  Device? device(String id) => _devices[id];
  Group? group(String id) => groups.where((g) => g.id == id).firstOrNull;
  List<Device> inGroup(Group g) => [for (final d in _devices.values) if (g.devices.contains(d.id)) d];
  bool groupOn(Group g) => inGroup(g).any((d) => d.on && d.online && d.canSwitch);
  List<Device> get cameras => [for (final d in _devices.values) if (d.kind == Kind.camera) d];
  bool busy(String id) => (_busy[id] ?? 0) > 0;
  List<HomeEvent> get open => [for (final e in events) if (!e.done && e.level != Level.info) e];

  /// Shows the change at once, asks the device, and puts the old state back if the device did not do it.
  Future<bool> change(Device wanted) async {
    final before = _devices[wanted.id];
    if (before == null) return false;
    if (!before.online) {
      problem.value = t('${before.name} đang mất kết nối nên chưa làm được.', '${before.name} is offline, so nothing was changed.');
      return false;
    }
    _devices[wanted.id] = wanted;
    _busy.update(wanted.id, (n) => n + 1, ifAbsent: () => 1);
    notifyListeners();
    try {
      await link.send(wanted);
      return true;
    } catch (_) {
      if (identical(_devices[wanted.id], wanted)) _devices[wanted.id] = before;
      problem.value = t('${before.name} không trả lời. Hãy thử lại.', '${before.name} did not answer. Try again.');
      return false;
    } finally {
      _busy.update(wanted.id, (n) => n - 1);
      notifyListeners();
    }
  }

  Future<bool> toggle(Device d) => change(d.copyWith(on: !d.on, level: !d.on && d.level == 0 ? 1 : null));

  /// One device after another, a moment apart, so that the change walks through the house.
  Future<void> run(Iterable<Act> acts) async {
    final sent = <Future<bool>>[];
    for (final s in acts) {
      final d = _devices[s.device];
      if (d == null || !d.online) continue;
      final wanted = d.copyWith(on: s.on, level: s.level, target: s.target);
      if (wanted.on == d.on && wanted.level == d.level && wanted.target == d.target) continue;
      sent.add(change(wanted));
      if (stepPause > Duration.zero) await Future<void>.delayed(stepPause);
    }
    await Future.wait(sent);
  }

  /// Runs a scene and returns the devices as they were, so that it can be undone.
  List<Device> runScene(Scene scene) {
    final before = [for (final s in scene.acts) ?_devices[s.device]];
    unawaited(run(scene.acts));
    return before;
  }

  void restore(List<Device> before) {
    for (final d in before) {
      if (d.online) unawaited(change(d));
    }
  }

  void addDevice(Device d) {
    _devices[d.id] = d;
    notifyListeners();
  }

  void rename(Device d, String name) {
    if (name != '${d.name}') addDevice(d.copyWith(name: Tx.same(name)));
  }

  Future<void> switchGroup(Group g, bool on) => run([for (final d in inGroup(g)) if (d.canSwitch) Act(d.id, on: on)]);

  /// Adds the group, or replaces the one with the same id.
  void saveGroup(Group group) {
    final known = groups.any((g) => g.id == group.id);
    groups = known ? [for (final g in groups) g.id == group.id ? group : g] : [...groups, group];
    notifyListeners();
  }

  void removeGroup(Group group) {
    groups = [for (final g in groups) if (g.id != group.id) g];
    notifyListeners();
  }

  /// Adds the user, or replaces the one with the same id.
  void saveUser(User user) {
    final known = users.any((u) => u.id == user.id);
    users = known ? [for (final u in users) u.id == user.id ? user : u] : [...users, user];
    notifyListeners();
  }

  void removeUser(User user) {
    if (user.owner) return;
    users = [for (final u in users) if (u.id != user.id) u];
    notifyListeners();
  }

  void addRule(Rule rule) {
    rules = [rule, ...rules];
    notifyListeners();
  }

  void switchRule(Rule rule) {
    rules = [for (final r in rules) r.id == rule.id ? r.copyWith(on: !r.on) : r];
    notifyListeners();
  }

  void removeRule(Rule rule) {
    rules = [for (final r in rules) if (r.id != rule.id) r];
    notifyListeners();
  }

  void finish(HomeEvent event) {
    events = [for (final e in events) e.id == event.id ? e.finished() : e];
    notifyListeners();
  }

  void setEasy(bool value) {
    easy = value;
    prefs?.setBool('easy', value);
    notifyListeners();
  }

  void setTheme(ThemeMode value) {
    theme = value;
    prefs?.setString('theme', value.name);
    notifyListeners();
  }

  void setLang(Lang value) {
    lang.value = value;
    prefs?.setString('lang', value.name);
    notifyListeners();
  }
}

/// Gives the home to every page and rebuilds the ones that use it.
class Home extends InheritedNotifier<HomeStore> {
  const Home({required HomeStore store, required super.child, super.key}) : super(notifier: store);
  static HomeStore of(BuildContext context) => context.dependOnInheritedWidgetOfExactType<Home>()!.notifier!;
}

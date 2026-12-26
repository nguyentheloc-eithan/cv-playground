import 'dart:async';

import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/widgets.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'api.dart';
import 'labels.dart';
import 'watch.dart';

/// Connection, latest status and the alarm. Asks the backend for its status every 1.5 seconds.
class AppState extends ChangeNotifier with WidgetsBindingObserver {
  Api? api;
  String address = '', token = '', name = '';
  PondStatus? status;
  String? error;
  bool loaded = false;
  int? _mutedUpTo;
  DateTime _lastGood = DateTime.now();
  Timer? _timer;
  bool _busy = false, _ringing = false;
  late final AudioPlayer _player = AudioPlayer(playerId: 'alarm');
  final Watch _watch = Watch();
  bool watching = true, noticesAllowed = true; // keep checking while the phone is locked
  bool _visible = true, _toldLost = false;
  int? _latest;
  final Set<int> _told = {};
  List<PondEvent> recent = const [];
  final List<PondEvent> notices = []; // fish, objects, faults: shown for a while
  ({String name, double share})? upload;

  /// No answer for a while: the pond may be unwatched and the app cannot know.
  bool get unreachable => error != null && DateTime.now().difference(_lastGood).inSeconds >= 5;
  List<PondEvent> get urgent => status?.urgent ?? const [];
  bool get someoneInWater => urgent.any((e) => e.inWater);
  bool get muted => !someoneInWater && urgent.isNotEmpty && _mutedUpTo != null && urgent.first.id <= _mutedUpTo!;

  Future<void> load() async {
    WidgetsBinding.instance.addObserver(this);
    final prefs = await SharedPreferences.getInstance();
    address = prefs.getString('address') ?? '';
    token = prefs.getString('token') ?? '';
    name = prefs.getString('name') ?? '';
    watching = prefs.getBool('watching') ?? true;
    if (address.isNotEmpty) {
      api = Api(address, token);
      _start();
    }
    loaded = true;
    notifyListeners();
  }

  /// Tries the connection first, so wrong settings are never saved.
  Future<void> connect(String address, String token, String name) async {
    final next = Api(address, token.trim());
    try {
      status = await next.status();
    } catch (_) {
      next.close();
      rethrow;
    }
    api?.close();
    api = next;
    this.address = address.trim();
    this.token = token.trim();
    this.name = name.trim();
    error = null;
    _lastGood = DateTime.now();
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('address', this.address);
    await prefs.setString('token', this.token);
    await prefs.setString('name', this.name);
    _start();
    _ring();
    notifyListeners();
  }

  void _start() {
    _timer?.cancel();
    _timer = Timer.periodic(const Duration(milliseconds: 1500), (_) => refresh());
    _latest = null;
    _keepWatch();
    refresh();
  }

  Future<void> _keepWatch() async {
    await _watch.keepAwake(watching); // first: the question about notices may stay unanswered
    if (watching) noticesAllowed = await _watch.allowNotices();
    notifyListeners();
  }

  Future<void> setWatching(bool on) async {
    watching = on;
    await (await SharedPreferences.getInstance()).setBool('watching', on);
    await _keepWatch();
  }

  Future<void> refresh() async {
    final current = api;
    if (_busy || current == null) return;
    _busy = true;
    try {
      final next = await current.status();
      if (current != api) return;
      status = next;
      error = null;
      _lastGood = DateTime.now();
      await _tell(current, next);
    } on ApiError catch (e) {
      if (current == api) error = e.message;
    } finally {
      _busy = false;
    }
    if (watching) _watch.keepAwake(true); // a phone call may have stopped it
    if (!_visible && !_toldLost && DateTime.now().difference(_lastGood).inSeconds > 60) {
      _toldLost = true;
      _watch.notice(
        0,
        'Mất liên lạc với máy chủ',
        'Điện thoại sẽ không nhận được báo động của ao cho tới khi kết nối lại.',
      );
    }
    _ring();
    notifyListeners();
  }

  /// Notices for what is new: on the lock screen when the app is not visible, otherwise as a card.
  Future<void> _tell(Api api, PondStatus next) async {
    if (_toldLost) {
      _toldLost = false;
      _watch.clear(0);
    }
    if (!_visible) {
      for (final e in next.urgent.where((e) => _told.add(e.id))) {
        _watch.notice(e.id, 'KHẨN CẤP: ${eventTitle(e)}', 'Đến ngay. Mở app để xem hình.');
      }
    }
    for (final id in _told.difference({for (final e in next.urgent) e.id})) {
      _told.remove(id);
      _watch.clear(id);
    }
    final before = _latest;
    if (before != null && next.latest <= before) return;
    recent = await api.events();
    _latest = next.latest; // only now: when asking failed, the next round tries again
    if (before == null) return;
    for (final e in recent.where((e) => e.id > before && !e.urgent)) {
      notices.insert(0, e);
      Timer(const Duration(seconds: 15), () => closeNotice(e)); // it stays in the list of events
      if (!_visible) _watch.notice(e.id, eventTitle(e), clock(e.time));
    }
  }

  void closeNotice(PondEvent event) {
    if (notices.remove(event)) notifyListeners();
  }

  /// Kept here so that it goes on when another page is opened.
  Future<PondVideo> send(String name, Stream<List<int>> data, int size) async {
    upload = (name: name, share: 0);
    notifyListeners();
    try {
      return await api!.upload(name, data, size, (share) {
        if (share < 1 && share - upload!.share < 0.01) return;
        upload = (name: name, share: share);
        notifyListeners();
      });
    } finally {
      upload = null;
      notifyListeners();
    }
  }

  Future<void> accept(List<PondEvent> events, {bool falseAlarm = false}) async {
    for (final event in events) {
      await api!.ack(event.id, name);
      if (falseAlarm) await api!.review(event.id, false);
    }
    await refresh();
  }

  void mute() {
    _mutedUpTo = urgent.firstOrNull?.id;
    _ring();
    notifyListeners();
  }

  Future<void> _ring() async {
    final want = urgent.isNotEmpty && !muted;
    if (want == _ringing) return;
    _ringing = want;
    try {
      if (want) {
        // Alarm use: heard even when the phone's ring switch is off.
        await _player.setAudioContext(
          AudioContext(
            iOS: AudioContextIOS(category: AVAudioSessionCategory.playback),
            android: const AudioContextAndroid(
              usageType: AndroidUsageType.alarm,
              contentType: AndroidContentType.sonification,
              audioFocus: AndroidAudioFocus.gainTransient,
            ),
          ),
        );
        await _player.setReleaseMode(ReleaseMode.loop);
        await _player.play(AssetSource('alarm.wav'), volume: 1);
      } else {
        await _player.stop();
      }
    } catch (e) {
      debugPrint('Alarm sound failed: $e'); // the alarm screen is still shown
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    _visible = state == AppLifecycleState.resumed || state == AppLifecycleState.inactive;
    if (state == AppLifecycleState.resumed) {
      if (!watching) _lastGood = DateTime.now(); // time asleep is not time without an answer
      refresh();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _timer?.cancel();
    api?.close();
    _player.dispose();
    _watch.dispose();
    super.dispose();
  }
}

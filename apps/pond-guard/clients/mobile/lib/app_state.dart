import 'dart:async';

import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/widgets.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'api.dart';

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
  final AudioPlayer _player = AudioPlayer();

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
    refresh();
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
    } on ApiError catch (e) {
      if (current == api) error = e.message;
    } finally {
      _busy = false;
    }
    _ring();
    notifyListeners();
  }

  Future<void> accept(PondEvent event, {bool falseAlarm = false}) async {
    await api!.ack(event.id, name);
    if (falseAlarm) await api!.review(event.id, false);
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
    if (state == AppLifecycleState.resumed) {
      _lastGood = DateTime.now(); // time asleep is not time without an answer
      refresh();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _timer?.cancel();
    api?.close();
    _player.dispose();
    super.dispose();
  }
}

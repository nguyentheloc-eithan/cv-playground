import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';

/// Keeps the app awake while the iPhone is locked, and shows notices on the lock screen.
///
/// iOS stops an app that is not on screen unless it plays sound, so this plays silence. That needs no paid Apple
/// account and no server on the Internet, but it stops when the app is swiped away or the phone restarts.
class Watch {
  static final supported = !kIsWeb && defaultTargetPlatform == TargetPlatform.iOS;
  late final _player = AudioPlayer(playerId: 'silence');
  final _notices = FlutterLocalNotificationsPlugin();
  bool _ready = false;

  static final _context = AudioContext(
    iOS: AudioContextIOS(
      category: AVAudioSessionCategory.playback,
      options: const {AVAudioSessionOptions.mixWithOthers},
    ),
  );

  Future<void> keepAwake(bool on) async {
    if (!supported) return;
    try {
      if (!on) return await _player.stop();
      if (_player.state == PlayerState.playing) return;
      await _player.setAudioContext(_context);
      await _player.setReleaseMode(ReleaseMode.loop);
      await _player.play(AssetSource('silence.wav'));
    } catch (e) {
      debugPrint('Staying awake failed: $e');
    }
  }

  /// Asks for permission the first time.
  Future<bool> allowNotices() async {
    if (!supported) return true;
    try {
      if (!_ready) {
        await _notices.initialize(
          settings: const InitializationSettings(
            iOS: DarwinInitializationSettings(
              requestAlertPermission: false,
              requestBadgePermission: false,
              requestSoundPermission: false,
            ),
          ),
        );
        _ready = true;
      }
      final ios = _notices.resolvePlatformSpecificImplementation<IOSFlutterLocalNotificationsPlugin>();
      return await ios?.requestPermissions(alert: true, sound: true) ?? false;
    } catch (e) {
      debugPrint('Notices are not available: $e');
      return false;
    }
  }

  Future<void> notice(int id, String title, String body) async {
    if (!_ready) return;
    try {
      await _notices.show(
        id: id,
        title: title,
        body: body,
        notificationDetails: const NotificationDetails(iOS: DarwinNotificationDetails(presentSound: true)),
      );
    } catch (e) {
      debugPrint('Notice failed: $e');
    }
  }

  Future<void> clear(int id) async {
    if (!_ready) return;
    try {
      await _notices.cancel(id: id);
    } catch (e) {
      debugPrint('Removing a notice failed: $e');
    }
  }

  void dispose() => _player.dispose();
}

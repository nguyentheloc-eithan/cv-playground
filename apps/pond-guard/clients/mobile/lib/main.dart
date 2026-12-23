import 'package:flutter/material.dart';

import 'app_state.dart';
import 'pages/alarm_page.dart';
import 'pages/events_page.dart';
import 'pages/home_page.dart';
import 'pages/settings_page.dart';
import 'pages/videos_page.dart';
import 'labels.dart';
import 'theme.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  final state = AppState();
  runApp(PondGuardApp(state: state));
  state.load();
}

class PondGuardApp extends StatelessWidget {
  const PondGuardApp({super.key, required this.state});
  final AppState state;

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'Pond Guard',
    debugShowCheckedModeBanner: false,
    theme: pondTheme(),
    // The alarm sits above every page and dialog.
    builder: (context, child) => ListenableBuilder(
      listenable: state,
      builder: (context, _) => Stack(
        children: [
          child!,
          if (state.notices.isNotEmpty) Notices(state: state),
          if (state.urgent.isNotEmpty) AlarmPage(state: state),
        ],
      ),
    ),
    home: ListenableBuilder(
      listenable: state,
      builder: (context, _) {
        if (!state.loaded) return const Scaffold(body: Center(child: CircularProgressIndicator()));
        if (state.api == null) {
          return Scaffold(body: SettingsPage(state: state));
        }
        return Shell(state: state);
      },
    ),
  );
}

class Shell extends StatefulWidget {
  const Shell({super.key, required this.state});
  final AppState state;

  @override
  State<Shell> createState() => _ShellState();
}

class _ShellState extends State<Shell> {
  int _tab = 0;

  @override
  Widget build(BuildContext context) => Scaffold(
    body: switch (_tab) {
      0 => HomePage(state: widget.state, openVideos: () => setState(() => _tab = 1)),
      1 => VideosPage(state: widget.state),
      _ => EventsPage(state: widget.state),
    },
    bottomNavigationBar: NavigationBar(
      selectedIndex: _tab,
      onDestinationSelected: (i) => setState(() => _tab = i),
      destinations: const [
        NavigationDestination(icon: Icon(Icons.water_outlined), selectedIcon: Icon(Icons.water), label: 'Ao'),
        NavigationDestination(
          icon: Icon(Icons.video_library_outlined),
          selectedIcon: Icon(Icons.video_library),
          label: 'Video',
        ),
        NavigationDestination(icon: Icon(Icons.history), label: 'Sự kiện'),
      ],
    ),
  );
}

/// Fish, objects and faults: one small card above the tabs. They all stay in the list of events.
class Notices extends StatelessWidget {
  const Notices({super.key, required this.state});
  final AppState state;

  @override
  Widget build(BuildContext context) {
    final e = state.notices.first, more = state.notices.length - 1;
    return SafeArea(
      child: Align(
        alignment: Alignment.bottomCenter,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(12, 0, 12, 76),
          child: Material(
            elevation: 8,
            color: raised,
            borderRadius: BorderRadius.circular(16),
            child: Padding(
              padding: const EdgeInsets.fromLTRB(16, 8, 4, 8),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Icon(eventIcon(e), color: amber),
                  const SizedBox(width: 12),
                  Flexible(
                    child: Text(
                      '${shortTitle(e)}${more > 0 ? ' (+$more)' : ''}',
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
                    ),
                  ),
                  TextButton(
                    onPressed: () => [...state.notices].forEach(state.closeNotice),
                    child: const Text('Đã thấy'),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Runs an action and shows its error at the bottom of the page.
Future<bool> attempt(BuildContext context, Future<void> Function() action, {String? done}) async {
  final messenger = ScaffoldMessenger.of(context);
  try {
    await action();
    if (done != null) messenger.showSnackBar(SnackBar(content: Text(done)));
    return true;
  } catch (e) {
    messenger.showSnackBar(SnackBar(content: Text('$e')));
    return false;
  }
}

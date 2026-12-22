import 'package:flutter/material.dart';

import 'app_state.dart';
import 'pages/alarm_page.dart';
import 'pages/events_page.dart';
import 'pages/home_page.dart';
import 'pages/settings_page.dart';

const pond = Color(0xFF0C5563);
const urgentRed = Color(0xFFC4351A);

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  final state = AppState();
  runApp(PondGuardApp(state: state));
  state.load();
}

class PondGuardApp extends StatelessWidget {
  const PondGuardApp({super.key, required this.state});
  final AppState state;

  ThemeData _theme(Brightness brightness) => ThemeData(
    colorScheme: ColorScheme.fromSeed(seedColor: pond, brightness: brightness, error: urgentRed, onError: Colors.white),
    inputDecorationTheme: const InputDecorationTheme(border: OutlineInputBorder()),
  );

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'Pond Guard',
    theme: _theme(Brightness.light),
    darkTheme: _theme(Brightness.dark),
    // The alarm sits above every page and dialog.
    builder: (context, child) => ListenableBuilder(
      listenable: state,
      builder: (context, _) => Stack(
        children: [
          child!,
          if (state.urgent.isNotEmpty) AlarmPage(key: ValueKey(state.urgent.first.id), state: state),
        ],
      ),
    ),
    home: ListenableBuilder(
      listenable: state,
      builder: (context, _) {
        if (!state.loaded) return const Scaffold(body: Center(child: CircularProgressIndicator()));
        if (state.api == null) {
          return Scaffold(
            body: SafeArea(child: SettingsPage(state: state)),
          );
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
    body: SafeArea(
      child: switch (_tab) {
        0 => HomePage(state: widget.state),
        1 => EventsPage(state: widget.state),
        _ => SettingsPage(state: widget.state),
      },
    ),
    bottomNavigationBar: NavigationBar(
      selectedIndex: _tab,
      onDestinationSelected: (i) => setState(() => _tab = i),
      destinations: const [
        NavigationDestination(icon: Icon(Icons.videocam_outlined), selectedIcon: Icon(Icons.videocam), label: 'Ao cá'),
        NavigationDestination(icon: Icon(Icons.history), label: 'Sự kiện'),
        NavigationDestination(
          icon: Icon(Icons.settings_outlined),
          selectedIcon: Icon(Icons.settings),
          label: 'Cài đặt',
        ),
      ],
    ),
  );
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

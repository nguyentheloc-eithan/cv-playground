import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'icons.dart';
import 'model/store.dart';
import 'pages/alerts_page.dart';
import 'pages/connect_page.dart';
import 'pages/home_page.dart';
import 'pages/me_page.dart';
import 'pages/timers_page.dart';
import 'text.dart';
import 'theme.dart';
import 'widgets/parts.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  SystemChrome.setEnabledSystemUIMode(SystemUiMode.edgeToEdge);
  LicenseRegistry.addLicense(() async* {
    yield LicenseEntryWithLineBreaks(['Be Vietnam Pro'], await rootBundle.loadString('assets/fonts/OFL.txt'));
    yield LicenseEntryWithLineBreaks(['Fluent UI System Icons'], await rootBundle.loadString('assets/fonts/Icons-LICENSE.txt'));
  });
  final prefs = await SharedPreferences.getInstance();
  lang.value = Lang.values.asNameMap()[prefs.getString('lang')] ?? Lang.vi;
  runApp(SmartHomeApp(store: HomeStore(prefs: prefs)));
}

class SmartHomeApp extends StatelessWidget {
  const SmartHomeApp({required this.store, super.key});
  final HomeStore store;

  @override
  Widget build(BuildContext context) => Home(
    store: store,
    child: Builder(
      builder: (context) {
        final home = Home.of(context);
        return MaterialApp(
          title: 'Nhà Mình',
          debugShowCheckedModeBanner: false,
          theme: buildTheme(Brightness.light),
          darkTheme: buildTheme(Brightness.dark),
          themeMode: home.theme,
          // Easy mode makes every page larger, on top of the text size chosen on the phone.
          builder: (context, child) {
            final media = MediaQuery.of(context);
            final scale = media.textScaler.scale(14) / 14 * (home.easy ? 1.25 : 1);
            return MediaQuery(data: media.copyWith(textScaler: TextScaler.linear(scale.clamp(1, 2))), child: child!);
          },
          home: const Shell(),
        );
      },
    ),
  );
}

class Shell extends StatefulWidget {
  const Shell({super.key});
  @override
  State<Shell> createState() => _ShellState();
}

class _ShellState extends State<Shell> {
  int _tab = 0;
  HomeStore? _home;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final home = Home.of(context);
    if (_home == home) return;
    _home?.problem.removeListener(_tell);
    _home = home..problem.addListener(_tell);
  }

  @override
  void dispose() {
    _home?.problem.removeListener(_tell);
    super.dispose();
  }

  void _tell() {
    final text = _home!.problem.value;
    if (text == null) return;
    say(context, text);
    _home!.problem.value = null;
  }

  @override
  Widget build(BuildContext context) {
    void go(int tab) => setState(() => _tab = tab);
    final waiting = Home.of(context).open.length;
    final tabs = [
      (Ic.home, Ic.homeOn, t('Nhà', 'Home')),
      (Ic.clock, Ic.clockOn, t('Hẹn giờ', 'Timers')),
      (Ic.plus, Ic.plusOn, t('Thêm', 'Add')),
      (Ic.bell, Ic.bellOn, t('Thông báo', 'Alerts')),
      (Ic.person, Ic.personOn, t('Tôi', 'Me')),
    ];
    Widget icon(int i, IconData data) => i == 3 && waiting > 0 ? Badge(label: Text('$waiting'), child: Icon(data)) : Icon(data);
    return Scaffold(
      body: switch (_tab) {
        0 => HomePage(openAlerts: () => go(3)),
        1 => const TimersPage(),
        2 => ConnectPage(goHome: () => go(0)),
        3 => const AlertsPage(),
        _ => const MePage(),
      },
      bottomNavigationBar: DecoratedBox(
        position: DecorationPosition.foreground,
        decoration: BoxDecoration(border: Border(top: BorderSide(color: context.c.stroke))),
        child: MediaQuery.withClampedTextScaling(
          maxScaleFactor: 1.1,
          child: NavigationBar(
            selectedIndex: _tab,
            onDestinationSelected: go,
            destinations: [for (final (i, (off, on, label)) in tabs.indexed) NavigationDestination(icon: icon(i, off), selectedIcon: icon(i, on), label: label)],
          ),
        ),
      ),
    );
  }
}

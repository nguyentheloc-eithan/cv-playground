import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';

import 'api.dart';
import 'theme.dart';
import 'widgets.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key, required this.api});
  final Api api;

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  List<Map<String, dynamic>> _events = [];
  List<Map<String, dynamic>> _alerts = [];
  Timer? _timer;
  String? _error;
  int _tab = 0;
  bool _loading = false;
  bool _loaded = false;

  @override
  void initState() {
    super.initState();
    _refresh();
    _timer = Timer.periodic(const Duration(seconds: 3), (_) => _refresh());
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  Future<void> _refresh() async {
    if (_loading) return;
    _loading = true;
    try {
      final alerts = await widget.api.alerts();
      final events = await widget.api.events();
      if (!mounted) return;
      // "info" alerts (unknown person) show in the list without a sound.
      final known = _alerts.map((a) => a['id']).toSet();
      if (alerts.any((a) => _urgent(a) && !known.contains(a['id']))) {
        HapticFeedback.vibrate();
        SystemSound.play(SystemSoundType.alert);
      }
      setState(() {
        _alerts = alerts;
        _events = events;
        _error = null;
        _loaded = true;
      });
    } on ApiException catch (e) {
      if (mounted) {
        setState(
          () => _error = e.status == 401
              ? 'Session ended. Restart the app to sign in again.'
              : e.message,
        );
      }
    } catch (_) {
      if (mounted) setState(() => _error = 'Cannot reach the server');
    } finally {
      _loading = false;
    }
  }

  bool _urgent(Map<String, dynamic> a) =>
      a['acked'] != true && a['level'] != 'info';

  Future<void> _acknowledge(int id) async {
    try {
      await widget.api.acknowledge(id);
      await _refresh();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text('$e')));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final open = _alerts.where(_urgent).length;
    final showAlerts = _tab == 1;
    return Scaffold(
      appBar: AppBar(title: Text(showAlerts ? 'Alerts' : 'People log')),
      body: Column(
        children: [
          if (_error != null)
            NoticeBanner(
              text: _error!,
              color: Sv.warning,
              soft: Sv.warningSoft,
            ),
          if (open > 0 && !showAlerts)
            GestureDetector(
              onTap: () => setState(() => _tab = 1),
              child: NoticeBanner(
                text: '$open open security alert${open > 1 ? 's' : ''}',
                color: Sv.danger,
                soft: Sv.dangerSoft,
              ),
            ),
          Expanded(
            child: !_loaded
                ? Center(child: Text(_error == null ? 'Loading…' : ''))
                : RefreshIndicator(
                    onRefresh: _refresh,
                    child: showAlerts ? _alertList() : _eventList(),
                  ),
          ),
        ],
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tab,
        onDestinationSelected: (i) => setState(() => _tab = i),
        destinations: [
          const NavigationDestination(
            icon: Icon(LucideIcons.list),
            label: 'Log',
          ),
          NavigationDestination(
            icon: Badge(
              isLabelVisible: open > 0,
              label: Text('$open'),
              child: const Icon(LucideIcons.siren),
            ),
            label: 'Alerts',
          ),
        ],
      ),
    );
  }

  Widget _list(List<Widget> rows, String emptyText) => ListView(
    physics: const AlwaysScrollableScrollPhysics(),
    padding: const EdgeInsets.all(16),
    children: rows.isEmpty
        ? [Center(child: Text(emptyText))]
        : [
            for (final row in rows)
              Padding(padding: const EdgeInsets.only(bottom: 12), child: row),
          ],
  );

  Widget _eventList() => _list([
    for (final e in _events) EventCard(api: widget.api, event: e),
  ], 'No entries yet');

  Widget _alertList() => _list([
    for (final a in _alerts)
      AlertCard(
        api: widget.api,
        alert: a,
        onAcknowledge: a['acked'] == true
            ? null
            : () => _acknowledge(a['id'] as int),
      ),
  ], 'No security alerts');
}

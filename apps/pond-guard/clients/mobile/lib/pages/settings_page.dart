import 'package:flutter/material.dart';

import '../app_state.dart';
import '../main.dart';
import '../theme.dart';
import '../watch.dart';

class _Welcome extends StatelessWidget {
  const _Welcome();

  @override
  Widget build(BuildContext context) => const Stack(alignment: Alignment.center, children: [Ripples(), Fish()]);
}

/// First start and later changes. Camera settings live in config.json on the server, not here.
class SettingsPage extends StatefulWidget {
  const SettingsPage({super.key, required this.state});
  final AppState state;

  @override
  State<SettingsPage> createState() => _SettingsPageState();
}

class _SettingsPageState extends State<SettingsPage> {
  late final _address = TextEditingController(text: widget.state.address);
  late final _token = TextEditingController(text: widget.state.token);
  late final _name = TextEditingController(text: widget.state.name);
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _address.dispose();
    _token.dispose();
    _name.dispose();
    super.dispose();
  }

  Future<void> _connect() async {
    if (_name.text.trim().isEmpty) return setState(() => _error = 'Nhập tên của bạn, để người khác biết ai đang tới.');
    final messenger = ScaffoldMessenger.of(context);
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await widget.state.connect(_address.text, _token.text, _name.text);
      messenger.showSnackBar(const SnackBar(content: Text('Đã kết nối')));
    } catch (e) {
      if (mounted) setState(() => _error = '$e');
    }
    if (mounted) setState(() => _busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    final connected = widget.state.api != null;
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 520),
        child: ListView(
          padding: EdgeInsets.fromLTRB(20, connected ? 0 : MediaQuery.paddingOf(context).top, 20, 24),
          children: [
            if (!connected) const SizedBox(height: 180, child: _Welcome()),
            Text(connected ? 'Cài đặt' : 'Canh ao cá\nngay từ điện thoại', style: headline),
            const SizedBox(height: 8),
            const Text(
              'Địa chỉ và token hiện ra trên máy tính khi bạn chạy run.sh. Điện thoại phải cùng mạng Wi-Fi.',
              style: TextStyle(fontSize: 16, height: 1.4, color: mist),
            ),
            const SizedBox(height: 24),
            TextField(
              controller: _address,
              keyboardType: TextInputType.url,
              autocorrect: false,
              decoration: const InputDecoration(labelText: 'Địa chỉ máy chủ', hintText: '192.168.1.20:8320'),
            ),
            const SizedBox(height: 16),
            TextField(
              controller: _token,
              autocorrect: false,
              enableSuggestions: false,
              decoration: const InputDecoration(labelText: 'Token'),
            ),
            const SizedBox(height: 16),
            TextField(
              controller: _name,
              textCapitalization: TextCapitalization.words,
              decoration: const InputDecoration(labelText: 'Tên của bạn'),
              onSubmitted: (_) => _connect(),
            ),
            if (_error != null)
              Padding(
                padding: const EdgeInsets.only(top: 16),
                child: Text(_error!, style: TextStyle(color: colors.error)),
              ),
            const SizedBox(height: 24),
            FilledButton(
              style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(48)),
              onPressed: _busy ? null : _connect,
              child: Text(_busy ? 'Đang kết nối…' : (connected ? 'Lưu' : 'Kết nối')),
            ),
            if (connected) ...[
              const SizedBox(height: 40),
              Text('Báo động', style: section),
              const SizedBox(height: 8),
              if (Watch.supported)
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Canh cả khi khóa màn hình'),
                  subtitle: const Text('Reo to kể cả khi máy đang để im lặng. Tốn thêm pin, nên cắm sạc ban đêm.'),
                  value: widget.state.watching,
                  onChanged: (on) => attempt(context, () => widget.state.setWatching(on)),
                ),
              if (Watch.supported && widget.state.watching && !widget.state.noticesAllowed)
                Text(
                  'Chưa được phép gửi thông báo. Mở Cài đặt của iPhone, chọn Pond Guard, bật Thông báo.',
                  style: TextStyle(color: colors.error),
                ),
              const SizedBox(height: 8),
              Text(
                '${Watch.supported ? 'Đừng vuốt tắt app: tắt hẳn hoặc khởi động lại máy thì app không reo nữa.' : 'App chỉ reo khi đang mở.'} '
                'Điện thoại phải còn pin và kết nối được với máy chủ. Hãy bật thêm Telegram trong config.json làm đường báo thứ hai.',
              ),
              const SizedBox(height: 12),
              OutlinedButton.icon(
                icon: const Icon(Icons.notifications_active_outlined),
                label: const Text('Thử báo động'),
                onPressed: () => attempt(context, () async {
                  await widget.state.api!.testAlert();
                  await widget.state.refresh();
                }),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

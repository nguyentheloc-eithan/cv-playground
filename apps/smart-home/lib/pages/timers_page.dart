import 'package:flutter/cupertino.dart' show CupertinoDatePicker, CupertinoDatePickerMode, CupertinoTheme, CupertinoThemeData, CupertinoTextThemeData;
import 'package:flutter/material.dart';

import '../icons.dart';
import '../model/models.dart';
import '../model/store.dart';
import '../text.dart';
import '../theme.dart';
import '../widgets/parts.dart';
import '../widgets/sheets.dart';

class TimersPage extends StatelessWidget {
  const TimersPage({super.key});

  @override
  Widget build(BuildContext context) {
    final home = Home.of(context);
    return PageBody(
      title: t('Hẹn giờ', 'Timers'),
      children: [
        for (final r in home.rules) RuleTile(r),
        OutlinedButton(onPressed: () => addTimer(context, home), child: Text(t('Thêm hẹn giờ', 'Add a timer'))),
        Heading(t('Chạm để chạy ngay', 'Run now')),
        Tiles(
          children: [
            for (final s in home.scenes)
              Panel(
                onTap: () {
                  final before = home.runScene(s);
                  say(context, t('Đã chạy “${s.name}”', '“${s.name}” is on'), action: t('Hoàn tác', 'Undo'), onAction: () => home.restore(before));
                },
                child: Line(icon: sceneIcon(s.icon), title: '${s.name}'),
              ),
          ],
        ),
      ],
    );
  }
}

class RuleTile extends StatelessWidget {
  const RuleTile(this.rule, {this.outlined = false, super.key});
  final Rule rule;
  final bool outlined;

  @override
  Widget build(BuildContext context) {
    final home = Home.of(context), r = rule, act = r.act, at = r.trigger.minutes;
    final what = act == null
        ? '${home.scenes.firstWhere((s) => s.id == r.scene).name}'
        : '${act.on ?? true ? t('Bật', 'Turn on') : t('Tắt', 'Turn off')} ${'${home.device(act.device)!.name}'.toLowerCase()}';
    final when = at == null ? t('Khi ${'${home.device(r.trigger.device!)!.name}'.toLowerCase()} ${r.trigger.event}', 'When the ${'${home.device(r.trigger.device!)!.name}'.toLowerCase()} ${r.trigger.event}') : clock(DateTime(2000, 1, 1, at ~/ 60, at % 60));
    return Panel(
      outlined: outlined,
      onTap: () => sheet<void>(
        context,
        (context) => SheetFrame(
          title: t('Xóa hẹn giờ này?', 'Delete this timer?'),
          save: t('Xóa', 'Delete'),
          onSave: () {
            home.removeRule(r);
            Navigator.pop(context);
          },
          children: [Line(icon: Ic.clock, title: when, detail: what)],
        ),
      ),
      child: Line(
        title: when,
        detail: what,
        trailing: Switch(value: r.on, onChanged: (_) => home.switchRule(r)),
      ),
    );
  }
}

Future<void> addTimer(BuildContext context, HomeStore home, {String? device}) async {
  final rule = await sheet<Rule>(context, (_) => _TimerSheet(device));
  if (rule != null) home.addRule(rule);
}

class _TimerSheet extends StatefulWidget {
  const _TimerSheet(this.device);
  final String? device;
  @override
  State<_TimerSheet> createState() => _TimerSheetState();
}

class _TimerSheetState extends State<_TimerSheet> {
  late String _device = widget.device ?? 'living-light';
  bool _on = true;
  DateTime _time = DateTime(2000, 1, 1, 18);

  @override
  Widget build(BuildContext context) {
    final home = Home.of(context);
    String name(Device d) => '${d.name}, ${'${home.room(d.room).name}'.toLowerCase()}';
    return SheetFrame(
      title: t('Thêm hẹn giờ', 'Add a timer'),
      onSave: () => Navigator.pop(
        context,
        Rule(id: 'r${home.now().microsecondsSinceEpoch}', trigger: Trigger.at(_time.hour * 60 + _time.minute), act: Act(_device, on: _on)),
      ),
      children: [
        SizedBox(
          height: 160,
          child: CupertinoTheme(
            data: CupertinoThemeData(textTheme: CupertinoTextThemeData(dateTimePickerTextStyle: context.type.titleLarge)),
            child: CupertinoDatePicker(mode: CupertinoDatePickerMode.time, use24hFormat: true, initialDateTime: _time, onDateTimeChanged: (v) => _time = v),
          ),
        ),
        SettingTile(
          label: t('Thiết bị', 'Device'),
          value: name(home.device(_device)!),
          onTap: () async {
            final wanted = await choose<String>(
              context,
              title: t('Chọn thiết bị', 'Choose a device'),
              selected: _device,
              options: [for (final d in home.devices) if (d.canSwitch) Option(d.id, '${d.name}', detail: '${home.room(d.room).name}', icon: iconOf(d))],
            );
            if (wanted != null) setState(() => _device = wanted);
          },
        ),
        Choices<bool>(values: const [true, false], selected: _on, label: (v) => v ? t('Bật', 'Turn on') : t('Tắt', 'Turn off'), onChanged: (v) => setState(() => _on = v)),
      ],
    );
  }
}

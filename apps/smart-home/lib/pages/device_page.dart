import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../icons.dart';
import '../model/models.dart';
import '../model/store.dart';
import '../text.dart';
import '../theme.dart';
import '../widgets/chart.dart';
import '../widgets/parts.dart';
import '../widgets/sheets.dart';
import 'timers_page.dart';

class DevicePage extends StatelessWidget {
  const DevicePage(this.id, {super.key});
  final String id;

  Future<void> _edit(BuildContext context, HomeStore home, Device d) async {
    final r = await askPlace(context, title: t('Sửa thiết bị', 'Edit device'), name: '${d.name}', room: d.room);
    if (r != null) home.edit(d, name: r.name, room: r.room);
  }

  @override
  Widget build(BuildContext context) {
    final home = Home.of(context), d = home.device(id)!, c = context.c;
    final heat = home.inRoom(d.room).where((s) => s.unit == '°C' && s.id != d.id).firstOrNull;
    final active = d.online && d.on && d.kind != Kind.lock;
    return Scaffold(
      appBar: AppBar(
        leading: IconButton(tooltip: t('Quay lại', 'Back'), icon: const Icon(Ic.back), onPressed: () => Navigator.pop(context)),
        actions: [
          IconButton(tooltip: t('Sửa thiết bị', 'Edit device'), icon: const Icon(Ic.settings), onPressed: () => _edit(context, home, d)),
          const SizedBox(width: Gap.s),
        ],
      ),
      body: CustomScrollView(
        slivers: [
          SliverToBoxAdapter(
            child: _Centre(
              child: Column(
                children: [
                  Container(
                    width: 104,
                    height: 104,
                    decoration: BoxDecoration(
                      color: c.surface,
                      borderRadius: BorderRadius.circular(28),
                      border: Border.all(color: c.stroke),
                    ),
                    child: Icon(iconOf(d), size: 48, color: active ? c.brand : c.ink3),
                  ),
                  const SizedBox(height: Gap.xl),
                  Text('${d.name}', textAlign: TextAlign.center, style: context.type.headlineSmall),
                  const SizedBox(height: Gap.m),
                  Pill(stateOf(d), color: d.online ? null : c.warn, background: d.online ? null : c.warnSoft),
                  const SizedBox(height: Gap.xl),
                  _Facts([
                    (t('Phòng', 'Room'), '${home.room(d.room).name}'),
                    if (heat != null) (t('Nhiệt độ', 'Temperature'), '${number(heat.value!)}°') else (t('Loại', 'Type'), '${d.kind.title}'),
                    (t('Kết nối', 'Connection'), d.link),
                  ]),
                ],
              ),
            ),
          ),
          // The white part reaches the bottom of the screen even when there is little on it.
          SliverLayoutBuilder(
            builder: (context, box) => SliverToBoxAdapter(
              child: Container(
                constraints: BoxConstraints(minHeight: math.max(0, box.viewportMainAxisExtent - box.precedingScrollExtent)),
                decoration: BoxDecoration(
                  color: c.surface,
                  borderRadius: const BorderRadius.vertical(top: Radius.circular(Corner.sheet)),
                ),
                child: Align(
                  alignment: Alignment.topCenter,
                  heightFactor: 1,
                  child: _Centre(
                    child: SafeArea(
                      top: false,
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        spacing: Gap.l,
                        children: [
                          if (!d.online)
                            Panel(
                              color: c.warnSoft,
                              child: Line(
                                icon: Ic.offline,
                                tint: c.warn,
                                title: t('Thiết bị mất kết nối', 'The device is offline'),
                                detail: [
                                  t('Kiểm tra pin hoặc nguồn điện.', 'Check its battery or power.'),
                                  if (d.lastSeen != null) t('Thấy lần cuối ${ago(d.lastSeen!, home.now())}.', 'Last seen ${ago(d.lastSeen!, home.now())}.'),
                                ].join(' '),
                              ),
                            )
                          else
                            ..._controls(context, home, d),
                          if (d.canSwitch) _timers(context, home, d),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }

  List<Widget> _controls(BuildContext context, HomeStore home, Device d) => switch (d.kind) {
    Kind.light => [
      _Power(d),
      Panel(
        outlined: true,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _Level(
              key: ValueKey(d.level),
              label: t('Độ sáng', 'Brightness'),
              value: d.level,
              onChanged: (v) => home.change(d.copyWith(level: v, on: true)),
            ),
            const SizedBox(height: Gap.s),
            Text(t('Màu ánh sáng', 'Light colour'), style: context.type.bodyLarge),
            const SizedBox(height: Gap.m),
            Choices<double>(
              values: const [0, .5, 1],
              selected: d.warmth < .25
                  ? 0
                  : d.warmth < .6
                  ? .5
                  : 1,
              label: (v) => v == 0
                  ? t('Trắng', 'White')
                  : v == 1
                  ? t('Vàng ấm', 'Warm')
                  : t('Tự nhiên', 'Natural'),
              onChanged: (v) => home.change(d.copyWith(warmth: v, on: true)),
            ),
          ],
        ),
      ),
    ],
    Kind.climate => [_Power(d), _Climate(d)],
    Kind.curtain => [
      Panel(
        outlined: true,
        child: Column(
          children: [
            _Level(
              key: ValueKey(d.on ? d.level : 0.0),
              label: t('Mở rèm', 'Open'),
              value: d.on ? d.level : 0,
              onChanged: (v) => home.change(d.copyWith(level: v, on: v > 0)),
            ),
            const SizedBox(height: Gap.s),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton(onPressed: () => home.change(d.copyWith(on: false, level: 0)), child: Text(t('Đóng hết', 'Close'))),
                ),
                const SizedBox(width: Gap.m),
                Expanded(
                  child: OutlinedButton(onPressed: () => home.change(d.copyWith(on: true, level: 1)), child: Text(t('Mở hết', 'Open'))),
                ),
              ],
            ),
          ],
        ),
      ),
    ],
    Kind.lock => [
      if (d.on)
        FilledButton(onPressed: () => home.change(d.copyWith(on: false)), child: Text(t('Khóa cửa', 'Lock')))
      else
        OutlinedButton(
          onPressed: () => sheet<void>(
            context,
            (context) => SheetFrame(
              title: t('Mở khóa cửa?', 'Unlock the door?'),
              save: t('Mở khóa', 'Unlock'),
              onSave: () {
                Navigator.pop(context);
                home.change(d.copyWith(on: true));
              },
              children: [Text(t('${d.name} sẽ mở ngay bây giờ.', '${d.name} will unlock now.'), style: context.type.bodyLarge)],
            ),
          ),
          child: Text(t('Mở khóa', 'Unlock')),
        ),
    ],
    Kind.sensor || Kind.meter => [
      if (d.history.length > 1)
        Panel(
          outlined: true,
          child: DayLine(values: d.history, unit: d.unit, now: home.now()),
        ),
    ],
    Kind.camera => [
      _Power(d),
      Panel(
        color: context.c.soft,
        child: Line(
          icon: Ic.info,
          tint: context.c.ink3,
          title: t('Chưa có hình', 'No picture yet'),
          detail: t('Hình sẽ hiện ở đây khi nối camera thật.', 'It will show here once a real camera is connected.'),
        ),
      ),
      for (final s in home.sightings[d.id] ?? const <Sighting>[])
        Line(
          title: switch (s.what) {
            Seen.person => t('Thấy người', 'A person'),
            Seen.vehicle => t('Thấy xe', 'A vehicle'),
            Seen.animal => t('Thấy con vật', 'An animal'),
            Seen.motion => t('Có chuyển động', 'Movement'),
          },
          trailing: Text(clock(s.time), style: context.type.bodyMedium!.copyWith(color: context.c.ink3)),
        ),
    ],
    Kind.relay || Kind.plug => [
      _Power(d),
      if (d.on)
        Panel(
          color: context.c.soft,
          child: Line(
            title: t('Đang dùng', 'Using'),
            trailing: Text('${number(d.watts)} W', style: context.type.bodyLarge),
          ),
        ),
    ],
  };

  Widget _timers(BuildContext context, HomeStore home, Device d) {
    final mine = [
      for (final r in home.rules)
        if (r.act?.device == d.id) r,
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: Gap.m,
      children: [
        for (final r in mine) RuleTile(r, outlined: true),
        SettingTile(
          label: t('Hẹn giờ', 'Timer'),
          value: t('Thêm', 'Add'),
          onTap: () => addTimer(context, home, device: d.id),
        ),
      ],
    );
  }
}

class _Centre extends StatelessWidget {
  const _Centre({required this.child});
  final Widget child;
  @override
  Widget build(BuildContext context) => Center(
    heightFactor: 1,
    child: ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 640),
      child: Padding(
        padding: const EdgeInsets.fromLTRB(Gap.l, Gap.l, Gap.l, Gap.xl),
        child: SizedBox(width: double.infinity, child: child),
      ),
    ),
  );
}

/// Three small facts side by side.
class _Facts extends StatelessWidget {
  const _Facts(this.facts);
  final List<(String, String)> facts;

  @override
  Widget build(BuildContext context) => Panel(
    padding: const EdgeInsets.symmetric(vertical: Gap.l),
    child: IntrinsicHeight(
      child: Row(
        children: [
          for (final (i, (label, value)) in facts.indexed) ...[
            if (i > 0) const VerticalDivider(width: 1),
            Expanded(
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: Gap.s),
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  spacing: Gap.xs,
                  children: [
                    FittedBox(
                      fit: BoxFit.scaleDown,
                      child: Text(label, style: context.type.bodyMedium!.copyWith(color: context.c.ink3)),
                    ),
                    FittedBox(
                      fit: BoxFit.scaleDown,
                      child: Text(value, style: context.type.bodyMedium),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ],
      ),
    ),
  );
}

class _Power extends StatelessWidget {
  const _Power(this.device);
  final Device device;
  @override
  Widget build(BuildContext context) {
    final d = device, home = Home.of(context);
    return Panel(
      outlined: true,
      onTap: () => home.toggle(d),
      child: Line(
        icon: Ic.power,
        tint: d.on ? context.c.brand : context.c.ink3,
        title: d.on ? t('Đang bật', 'On') : t('Đang tắt', 'Off'),
        trailing: Switch(value: d.on, onChanged: (_) => home.toggle(d)),
      ),
    );
  }
}

/// A slider that sends its value once, when the finger lets go.
class _Level extends StatefulWidget {
  const _Level({required this.label, required this.value, required this.onChanged, super.key});
  final String label;
  final double value;
  final ValueChanged<double> onChanged;
  @override
  State<_Level> createState() => _LevelState();
}

class _LevelState extends State<_Level> {
  late double _value = widget.value;
  @override
  Widget build(BuildContext context) => Column(
    children: [
      Row(
        children: [
          Expanded(child: Text(widget.label, style: context.type.bodyLarge)),
          Text('${(_value * 100).round()}%', style: context.type.bodyLarge!.copyWith(fontFeatures: tabular)),
        ],
      ),
      Slider(
        value: _value,
        divisions: 20,
        padding: const EdgeInsets.symmetric(vertical: Gap.l, horizontal: Gap.s),
        semanticFormatterCallback: (v) => '${(v * 100).round()}%',
        onChanged: (v) => setState(() => _value = v),
        onChangeEnd: widget.onChanged,
      ),
    ],
  );
}

(IconData, String, String) modeLook(CoolMode m) => switch (m) {
  CoolMode.cool => (Ic.cool, t('Làm lạnh', 'Cool'), t('Làm mát phòng đến nhiệt độ đã đặt', 'Cools the room to the set temperature')),
  CoolMode.dry => (Ic.dry, t('Hút ẩm', 'Dry'), t('Giảm độ ẩm, hợp ngày nồm', 'Takes moisture out of the air')),
  CoolMode.fan => (Ic.fan, t('Chỉ quạt', 'Fan only'), t('Thổi gió, không làm lạnh', 'Moves air without cooling')),
};

class _Climate extends StatelessWidget {
  const _Climate(this.device);
  final Device device;

  Future<void> _temperature(BuildContext context, HomeStore home) async {
    var now = device.target;
    final wanted = await sheet<int>(
      context,
      (_) => StatefulBuilder(
        builder: (context, setState) => SheetFrame(
          title: t('Đặt nhiệt độ', 'Set the temperature'),
          onSave: () => Navigator.pop(context, now),
          children: [
            Panel(
              outlined: true,
              child: Line(
                icon: Ic.temperature,
                title: t('Nhiệt độ', 'Temperature'),
                trailing: Row(
                  children: [
                    RoundButton(icon: Ic.minus, label: t('Giảm', 'Lower'), onTap: now <= 16 ? null : () => setState(() => now--)),
                    SizedBox(
                      width: 64,
                      child: FittedBox(
                        fit: BoxFit.scaleDown,
                        child: Text('$now°', style: context.type.titleLarge!.copyWith(fontFeatures: tabular)),
                      ),
                    ),
                    RoundButton(icon: Ic.add, label: t('Tăng', 'Higher'), onTap: now >= 30 ? null : () => setState(() => now++)),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
    if (wanted != null) await home.change(home.device(device.id)!.copyWith(target: wanted, on: true));
  }

  Future<void> _mode(BuildContext context, HomeStore home) async {
    final wanted = await choose<CoolMode>(
      context,
      title: t('Chọn chế độ', 'Choose the mode'),
      selected: device.mode,
      options: [for (final m in CoolMode.values) Option(m, modeLook(m).$2, detail: modeLook(m).$3, icon: modeLook(m).$1)],
    );
    if (wanted != null) await home.change(home.device(device.id)!.copyWith(mode: wanted, on: true));
  }

  @override
  Widget build(BuildContext context) {
    final home = Home.of(context);
    final (icon, mode, _) = modeLook(device.mode);
    Widget tile(String label, IconData icon, Color tint, String value, VoidCallback onTap) => Panel(
      color: context.c.soft,
      onTap: onTap,
      child: Column(
        spacing: Gap.s,
        children: [
          Text(label, textAlign: TextAlign.center, style: context.type.bodyMedium),
          Icon(icon, size: 28, color: tint),
          Text(value, textAlign: TextAlign.center, style: context.type.titleMedium),
        ],
      ),
    );
    return Panel(
      outlined: true,
      child: Tiles(
        least: 120,
        children: [
          tile(t('Nhiệt độ', 'Temperature'), Ic.temperature, context.c.warm, '${device.target}°', () => _temperature(context, home)),
          tile(t('Chế độ', 'Mode'), icon, context.c.brand, mode, () => _mode(context, home)),
        ],
      ),
    );
  }
}

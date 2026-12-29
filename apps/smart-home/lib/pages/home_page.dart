import 'package:flutter/material.dart';

import '../icons.dart';
import '../model/models.dart';
import '../model/store.dart';
import '../text.dart';
import '../theme.dart';
import '../widgets/parts.dart';
import 'device_page.dart';

class HomePage extends StatefulWidget {
  const HomePage({required this.openAlerts, super.key});
  final VoidCallback openAlerts;
  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  String? _room;

  @override
  Widget build(BuildContext context) {
    final home = Home.of(context), warnings = home.open;
    final rooms = [for (final r in home.rooms) if (home.inRoom(r.id).isNotEmpty) r];
    return PageBody(
      title: 'Nhà Mình',
      children: [
        if (warnings.isNotEmpty)
          Panel(
            color: context.c.warnSoft,
            onTap: widget.openAlerts,
            child: Line(icon: Ic.warning, tint: context.c.warn, title: '${warnings.first.title}', trailing: const Arrow()),
          ),
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          clipBehavior: Clip.none,
          child: Row(
            spacing: Gap.s,
            children: [
              ChoiceButton(label: t('Tất cả', 'All'), selected: _room == null, onTap: () => setState(() => _room = null)),
              for (final r in rooms) ChoiceButton(label: '${r.name}', selected: _room == r.id, onTap: () => setState(() => _room = r.id)),
            ],
          ),
        ),
        for (final r in rooms)
          if (_room == null || _room == r.id) ...[
            if (_room == null) Heading('${r.name}'),
            Tiles(children: [for (final d in home.inRoom(r.id)) DeviceTile(d)]),
          ],
      ],
    );
  }
}

/// The switch turns it on or off; anywhere else opens the device.
class DeviceTile extends StatelessWidget {
  const DeviceTile(this.device, {super.key});
  final Device device;

  @override
  Widget build(BuildContext context) {
    final d = device, c = context.c, home = Home.of(context);
    final active = d.online && d.on && d.canSwitch;
    return Panel(
      onTap: () => open(context, DevicePage(d.id)),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            height: 40,
            child: Row(
              children: [
                Icon(iconOf(d), size: 28, color: active ? c.brand : c.ink3),
                const Spacer(),
                if (d.canSwitch && d.online)
                  Semantics(
                    label: '${d.name}',
                    child: Switch(value: d.on, onChanged: (_) => home.toggle(d)),
                  )
                else
                  const Arrow(),
              ],
            ),
          ),
          const SizedBox(height: Gap.l),
          Text('${d.name}', style: context.type.bodyLarge),
          Text(stateOf(d), style: context.type.bodyMedium!.copyWith(color: d.online ? c.ink3 : c.warn)),
        ],
      ),
    );
  }
}

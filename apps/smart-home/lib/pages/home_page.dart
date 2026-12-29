import 'package:flutter/material.dart';

import '../icons.dart';
import '../model/models.dart';
import '../model/store.dart';
import '../text.dart';
import '../theme.dart';
import '../widgets/parts.dart';
import '../widgets/sheets.dart';
import 'device_page.dart';

class HomePage extends StatelessWidget {
  const HomePage({required this.openAlerts, super.key});
  final VoidCallback openAlerts;

  @override
  Widget build(BuildContext context) {
    final home = Home.of(context), warnings = home.open;
    return PageBody(
      title: 'Nhà Mình',
      children: [
        if (warnings.isNotEmpty)
          Panel(
            color: context.c.warnSoft,
            onTap: openAlerts,
            child: Line(icon: Ic.warning, tint: context.c.warn, title: '${warnings.first.title}', trailing: const Arrow()),
          ),
        _Title(t('Nhóm', 'Groups'), action: t('Tạo nhóm', 'New group'), onAction: () => editGroup(context, home)),
        for (final g in home.groups)
          Panel(
            onTap: () => open(context, GroupPage(g.id)),
            child: Line(
              title: '${g.name}',
              detail: t('${home.inGroup(g).length} thiết bị', '${home.inGroup(g).length} devices'),
              trailing: _GroupSwitch(g),
            ),
          ),
        _Title(t('Thiết bị', 'Devices')),
        Tiles(children: [for (final d in home.devices) DeviceTile(d)]),
      ],
    );
  }
}

class _Title extends StatelessWidget {
  const _Title(this.text, {this.action, this.onAction});
  final String text;
  final String? action;
  final VoidCallback? onAction;
  @override
  Widget build(BuildContext context) => ConstrainedBox(
    constraints: const BoxConstraints(minHeight: 48),
    child: Row(
      children: [
        Expanded(child: Text(text, style: context.type.titleMedium)),
        if (action != null) TextButton(onPressed: onAction, child: Text(action!)),
      ],
    ),
  );
}

class _GroupSwitch extends StatelessWidget {
  const _GroupSwitch(this.group);
  final Group group;
  @override
  Widget build(BuildContext context) {
    final home = Home.of(context);
    return Semantics(
      label: '${group.name}',
      child: Switch(value: home.groupOn(group), onChanged: home.inGroup(group).any((d) => d.canSwitch) ? (on) => home.switchGroup(group, on) : null),
    );
  }
}

class GroupPage extends StatelessWidget {
  const GroupPage(this.id, {super.key});
  final String id;

  @override
  Widget build(BuildContext context) {
    final home = Home.of(context), g = home.group(id);
    if (g == null) return const Scaffold();
    return Scaffold(
      appBar: AppBar(
        leading: IconButton(tooltip: t('Quay lại', 'Back'), icon: const Icon(Ic.back), onPressed: () => Navigator.pop(context)),
        titleSpacing: 0,
        title: Text('${g.name}'),
        actions: [
          IconButton(
            tooltip: t('Xóa nhóm', 'Delete group'),
            icon: const Icon(Ic.delete),
            onPressed: () async {
              final yes = await confirmDelete(context, title: t('Xóa nhóm này?', 'Delete this group?'), detail: t('Các thiết bị trong nhóm vẫn còn.', 'Its devices stay.'));
              if (!yes || !context.mounted) return;
              Navigator.pop(context);
              home.removeGroup(g);
            },
          ),
          IconButton(tooltip: t('Sửa nhóm', 'Edit group'), icon: const Icon(Ic.settings), onPressed: () => editGroup(context, home, group: g)),
          const SizedBox(width: Gap.s),
        ],
      ),
      body: PageBody(
        children: [
          Panel(child: Line(title: t('Bật tắt cả nhóm', 'Whole group'), trailing: _GroupSwitch(g))),
          Tiles(children: [for (final d in home.inGroup(g)) DeviceTile(d)]),
        ],
      ),
    );
  }
}

/// Makes a group, or changes [group].
Future<void> editGroup(BuildContext context, HomeStore home, {Group? group}) {
  final chosen = {...?group?.devices};
  return sheet<void>(
    context,
    (_) => StatefulBuilder(
      builder: (context, setState) => NameSheet(
        title: group == null ? t('Tạo nhóm', 'New group') : t('Sửa nhóm', 'Edit group'),
        name: '${group?.name ?? ''}',
        canSave: chosen.isNotEmpty,
        onSave: (name) {
          home.saveGroup(Group(group?.id ?? 'g${home.now().microsecondsSinceEpoch}', name == '${group?.name}' ? group!.name : Tx.same(name), chosen));
          Navigator.pop(context);
        },
        children: [
          Text(t('Chọn thiết bị', 'Choose devices'), style: context.type.bodyMedium!.copyWith(color: context.c.ink3)),
          for (final d in home.devices)
            Semantics(
              selected: chosen.contains(d.id),
              child: Panel(
                outlined: true,
                chosen: chosen.contains(d.id),
                onTap: () => setState(() => chosen.contains(d.id) ? chosen.remove(d.id) : chosen.add(d.id)),
                child: Line(icon: iconOf(d), title: '${d.name}', trailing: chosen.contains(d.id) ? Icon(Ic.check, color: context.c.brand) : null),
              ),
            ),
        ],
      ),
    ),
  );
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

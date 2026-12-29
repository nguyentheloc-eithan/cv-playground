import 'package:flutter/material.dart';

import '../icons.dart';
import '../model/store.dart';
import '../text.dart';
import '../theme.dart';
import 'parts.dart';

Future<T?> sheet<T>(BuildContext context, WidgetBuilder builder) =>
    showModalBottomSheet<T>(context: context, isScrollControlled: true, useSafeArea: true, builder: builder);

/// Every change is made the same way: a title, the choices, then Cancel or Save.
class SheetFrame extends StatelessWidget {
  const SheetFrame({required this.title, required this.children, required this.onSave, this.save, super.key});
  final String title;
  final String? save;
  final List<Widget> children;
  final VoidCallback? onSave;

  @override
  Widget build(BuildContext context) => SafeArea(
    child: Padding(
      padding: EdgeInsets.fromLTRB(Gap.l, Gap.m, Gap.l, Gap.l + MediaQuery.viewInsetsOf(context).bottom),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              Expanded(child: Text(title, style: context.type.titleLarge)),
              IconButton(tooltip: t('Đóng', 'Close'), onPressed: () => Navigator.pop(context), icon: const Icon(Ic.close)),
            ],
          ),
          const SizedBox(height: Gap.m),
          Flexible(
            child: SingleChildScrollView(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [for (final (i, w) in children.indexed) Padding(padding: EdgeInsets.only(top: i == 0 ? 0 : Gap.m), child: w)],
              ),
            ),
          ),
          const SizedBox(height: Gap.xl),
          Row(
            children: [
              Expanded(child: OutlinedButton(onPressed: () => Navigator.pop(context), child: Text(t('Hủy', 'Cancel')))),
              const SizedBox(width: Gap.l),
              Expanded(child: FilledButton(onPressed: onSave, child: Text(save ?? t('Lưu', 'Save'), textAlign: TextAlign.center))),
            ],
          ),
        ],
      ),
    ),
  );
}

class Option<T> {
  const Option(this.value, this.title, {this.detail, this.icon, this.tint});
  final T value;
  final String title;
  final String? detail;
  final IconData? icon;
  final Color? tint;
}

/// Asks for one of [options]; null when the person cancels.
Future<T?> choose<T>(BuildContext context, {required String title, required T selected, required List<Option<T>> options}) {
  var now = selected;
  return sheet<T>(
    context,
    (_) => StatefulBuilder(
      builder: (context, setState) => SheetFrame(
        title: title,
        onSave: () => Navigator.pop(context, now),
        children: [
          for (final o in options)
            Semantics(
              selected: o.value == now,
              child: Panel(
                outlined: true,
                chosen: o.value == now,
                onTap: () => setState(() => now = o.value),
                child: Line(icon: o.icon, tint: o.tint, title: o.title, detail: o.detail),
              ),
            ),
        ],
      ),
    ),
  );
}

/// Name and room of a device, for a new one and for changing it later.
Future<({String name, String room})?> askPlace(BuildContext context, {required String title, required String name, required String room}) =>
    sheet(context, (_) => _PlaceSheet(title, name, room));

class _PlaceSheet extends StatefulWidget {
  const _PlaceSheet(this.title, this.name, this.room);
  final String title, name, room;
  @override
  State<_PlaceSheet> createState() => _PlaceSheetState();
}

class _PlaceSheetState extends State<_PlaceSheet> {
  late final _name = TextEditingController(text: widget.name);
  late String _room = widget.room;

  @override
  void dispose() {
    _name.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final rooms = Home.of(context).rooms;
    return SheetFrame(
      title: widget.title,
      onSave: () {
        final name = _name.text.trim();
        Navigator.pop(context, (name: name.isEmpty ? widget.name : name, room: _room));
      },
      children: [
        Text(t('Tên', 'Name'), style: context.type.bodyMedium!.copyWith(color: context.c.ink3)),
        TextField(controller: _name, maxLength: 40, decoration: const InputDecoration(counterText: '')),
        Text(t('Phòng', 'Room'), style: context.type.bodyMedium!.copyWith(color: context.c.ink3)),
        Choices(values: [for (final r in rooms) r.id], selected: _room, label: (id) => '${rooms.firstWhere((r) => r.id == id).name}', onChanged: (v) => setState(() => _room = v)),
      ],
    );
  }
}

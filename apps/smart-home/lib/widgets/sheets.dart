import 'package:flutter/material.dart';

import '../icons.dart';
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

/// A name, and under it whatever else belongs to the thing being made.
class NameSheet extends StatefulWidget {
  const NameSheet({required this.title, required this.onSave, this.name = '', this.canSave = true, this.children = const [], super.key});
  final String title, name;
  final bool canSave;
  final List<Widget> children;
  final ValueChanged<String> onSave;
  @override
  State<NameSheet> createState() => _NameSheetState();
}

class _NameSheetState extends State<NameSheet> {
  late final _name = TextEditingController(text: widget.name);

  @override
  void dispose() {
    _name.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: _name,
    builder: (context, _) => SheetFrame(
      title: widget.title,
      onSave: _name.text.trim().isEmpty || !widget.canSave ? null : () => widget.onSave(_name.text.trim()),
      children: [
        Text(t('Tên', 'Name'), style: context.type.bodyMedium!.copyWith(color: context.c.ink3)),
        TextField(controller: _name, maxLength: 40, decoration: const InputDecoration(counterText: '')),
        ...widget.children,
      ],
    ),
  );
}

Future<String?> askName(BuildContext context, {required String title, required String name}) =>
    sheet(context, (context) => NameSheet(title: title, name: name, onSave: (v) => Navigator.pop(context, v)));

/// Asks before something is removed.
Future<bool> confirmDelete(BuildContext context, {required String title, required String detail}) async =>
    await sheet<bool>(
      context,
      (context) => SheetFrame(
        title: title,
        save: t('Xóa', 'Delete'),
        onSave: () => Navigator.pop(context, true),
        children: [Text(detail, style: context.type.bodyLarge)],
      ),
    ) ??
    false;

import 'package:flutter/material.dart';

import '../icons.dart';
import '../model/models.dart';
import '../text.dart';
import '../theme.dart';

IconData iconOf(Device d) => switch (d.kind) {
  Kind.light => Ic.light,
  Kind.relay => Ic.power,
  Kind.plug => Ic.plug,
  Kind.climate => Ic.cool,
  Kind.curtain => Ic.curtain,
  Kind.lock => d.on ? Ic.unlocked : Ic.locked,
  Kind.sensor => d.unit == '°C' ? Ic.temperature : Ic.gauge,
  Kind.meter => Ic.flash,
  Kind.camera => d.on ? Ic.camera : Ic.cameraOff,
};

IconData sceneIcon(SceneIcon i) => switch (i) {
  SceneIcon.home => Ic.home,
  SceneIcon.away => Ic.leave,
  SceneIcon.sleep => Ic.night,
  SceneIcon.movie => Ic.movie,
  SceneIcon.custom => Ic.flash,
};

/// What a device is doing now, in one or two words.
String stateOf(Device d) {
  if (!d.online) return t('Mất kết nối', 'Offline');
  return switch (d.kind) {
    Kind.light => d.on ? '${(d.level * 100).round()}%' : t('Tắt', 'Off'),
    Kind.climate => d.on ? '${d.target}°' : t('Tắt', 'Off'),
    Kind.curtain => !d.on || d.level == 0 ? t('Đóng', 'Closed') : t('Mở ${(d.level * 100).round()}%', '${(d.level * 100).round()}% open'),
    Kind.lock => d.on ? t('Đang mở khóa', 'Unlocked') : t('Đã khóa', 'Locked'),
    Kind.sensor || Kind.meter => '${number(d.value ?? 0)} ${d.unit}',
    Kind.relay || Kind.plug || Kind.camera => d.on ? t('Đang bật', 'On') : t('Tắt', 'Off'),
  };
}

String ago(DateTime time, DateTime now) {
  final m = now.difference(time).inMinutes;
  if (m < 1) return t('vừa xong', 'just now');
  if (m < 60) return t('$m phút trước', '$m min ago');
  return t('${m ~/ 60} giờ trước', '${m ~/ 60} h ago');
}

void say(BuildContext context, String text, {String? action, VoidCallback? onAction}) {
  ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(
      SnackBar(
        content: Text(text),
        duration: const Duration(seconds: 4),
        persist: false,
        action: action == null ? null : SnackBarAction(label: action, onPressed: onAction!),
      ),
    );
}

Future<T?> open<T>(BuildContext context, Widget page) => Navigator.push<T>(context, MaterialPageRoute(builder: (_) => page));

/// A scrolling page of readable width.
class PageBody extends StatelessWidget {
  const PageBody({required this.children, this.title, this.gap = Gap.m, super.key});
  final List<Widget> children;
  final String? title;
  final double gap;

  @override
  Widget build(BuildContext context) => SafeArea(
    bottom: false,
    child: Align(
      alignment: Alignment.topCenter,
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 640),
        child: ListView(
          padding: EdgeInsets.fromLTRB(Gap.l, Gap.l, Gap.l, Gap.xl + MediaQuery.paddingOf(context).bottom),
          children: [
            if (title != null) Padding(padding: const EdgeInsets.only(bottom: Gap.l), child: Text(title!, style: context.type.headlineSmall)),
            for (final (i, w) in children.indexed) Padding(padding: EdgeInsets.only(top: i == 0 ? 0 : gap), child: w),
          ],
        ),
      ),
    ),
  );
}

class Heading extends StatelessWidget {
  const Heading(this.text, {super.key});
  final String text;
  @override
  Widget build(BuildContext context) => Padding(padding: const EdgeInsets.only(top: Gap.m), child: Text(text, style: context.type.titleMedium));
}

/// White, with a hairline where it lies on white. [chosen] is the blue selected state.
class Panel extends StatelessWidget {
  const Panel({required this.child, this.onTap, this.outlined = false, this.chosen = false, this.color, this.padding = const EdgeInsets.all(Gap.l), super.key});
  final Widget child;
  final VoidCallback? onTap;
  final bool outlined, chosen;
  final Color? color;
  final EdgeInsets padding;

  @override
  Widget build(BuildContext context) => Material(
    color: color ?? (chosen ? context.c.brandSoft : context.c.surface),
    clipBehavior: Clip.antiAlias,
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(Corner.card),
      side: chosen ? BorderSide(color: context.c.brand) : outlined ? BorderSide(color: context.c.stroke) : BorderSide.none,
    ),
    child: InkWell(onTap: onTap, child: Padding(padding: padding, child: child)),
  );
}

/// Icon, name, a quiet second line, and something on the right.
class Line extends StatelessWidget {
  const Line({required this.title, this.detail, this.icon, this.tint, this.trailing, super.key});
  final String title;
  final String? detail;
  final IconData? icon;
  final Color? tint;
  final Widget? trailing;

  @override
  Widget build(BuildContext context) => Row(
    children: [
      if (icon != null) ...[Icon(icon, color: tint ?? context.c.brand), const SizedBox(width: Gap.l)],
      Expanded(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(title, style: context.type.bodyLarge),
            if (detail != null) Text(detail!, style: context.type.bodyMedium!.copyWith(color: context.c.ink3)),
          ],
        ),
      ),
      if (trailing != null) ...[const SizedBox(width: Gap.m), trailing!],
    ],
  );
}

class Arrow extends StatelessWidget {
  const Arrow({super.key});
  @override
  Widget build(BuildContext context) => Icon(Ic.next, size: 20, color: context.c.ink3);
}

/// A setting on a grey tile: its name, what it is now, and an arrow.
class SettingTile extends StatelessWidget {
  const SettingTile({required this.label, required this.value, required this.onTap, super.key});
  final String label, value;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Panel(
    color: context.c.soft,
    onTap: onTap,
    child: Row(
      children: [
        Text(label, style: context.type.bodyLarge),
        const SizedBox(width: Gap.m),
        Expanded(child: Text(value, textAlign: TextAlign.end, style: context.type.bodyLarge!.copyWith(color: context.c.ink3))),
        const SizedBox(width: Gap.xs),
        const Arrow(),
      ],
    ),
  );
}

class Pill extends StatelessWidget {
  const Pill(this.text, {this.color, this.background, super.key});
  final String text;
  final Color? color, background;
  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: Gap.m, vertical: 6),
    decoration: BoxDecoration(color: background ?? context.c.stroke, borderRadius: BorderRadius.circular(99)),
    child: Text(text, style: context.type.bodyMedium!.copyWith(color: color ?? context.c.ink)),
  );
}

/// One of a few short choices.
class ChoiceButton extends StatelessWidget {
  const ChoiceButton({required this.label, required this.selected, required this.onTap, super.key});
  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Semantics(
    selected: selected,
    child: Panel(
      outlined: true,
      chosen: selected,
      onTap: onTap,
      padding: const EdgeInsets.symmetric(horizontal: Gap.l, vertical: Gap.m),
      child: Text(label, style: context.type.bodyMedium!.copyWith(color: selected ? context.c.brand : context.c.ink)),
    ),
  );
}

class Choices<T> extends StatelessWidget {
  const Choices({required this.values, required this.selected, required this.label, required this.onChanged, super.key});
  final List<T> values;
  final T selected;
  final String Function(T) label;
  final ValueChanged<T> onChanged;
  @override
  Widget build(BuildContext context) => Wrap(
    spacing: Gap.s,
    runSpacing: Gap.s,
    children: [for (final v in values) ChoiceButton(label: label(v), selected: v == selected, onTap: () => onChanged(v))],
  );
}

class RoundButton extends StatelessWidget {
  const RoundButton({required this.icon, required this.label, required this.onTap, super.key});
  final IconData icon;
  final String label;
  final VoidCallback? onTap;
  @override
  Widget build(BuildContext context) => IconButton.outlined(
    tooltip: label,
    onPressed: onTap,
    icon: Icon(icon, size: 20),
    style: IconButton.styleFrom(
      foregroundColor: context.c.brand,
      fixedSize: const Size.square(44),
      side: BorderSide(color: onTap == null ? context.c.stroke : context.c.brand),
    ),
  );
}

/// Things side by side, as many as fit, all in a row equally tall.
class Tiles extends StatelessWidget {
  const Tiles({required this.children, this.least = 150, super.key});
  final List<Widget> children;
  final double least;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      final size = least * MediaQuery.textScalerOf(context).scale(14) / 14;
      final n = ((box.maxWidth + Gap.m) / (size + Gap.m)).floor().clamp(1, 3);
      return Column(
        children: [
          for (var i = 0; i < children.length; i += n)
            Padding(
              padding: EdgeInsets.only(top: i == 0 ? 0 : Gap.m),
              child: IntrinsicHeight(
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    for (var j = i; j < i + n; j++) ...[
                      if (j > i) const SizedBox(width: Gap.m),
                      Expanded(child: j < children.length ? children[j] : const SizedBox()),
                    ],
                  ],
                ),
              ),
            ),
        ],
      );
    },
  );
}

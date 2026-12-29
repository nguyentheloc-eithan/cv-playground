import 'package:flutter/material.dart';

import '../icons.dart';
import '../model/store.dart';
import '../text.dart';
import '../theme.dart';
import '../widgets/parts.dart';
import '../widgets/sheets.dart';

class MePage extends StatelessWidget {
  const MePage({super.key});

  @override
  Widget build(BuildContext context) {
    final home = Home.of(context);
    String themeName(ThemeMode m) => switch (m) { ThemeMode.system => t('Theo máy', 'Same as phone'), ThemeMode.light => t('Sáng', 'Light'), ThemeMode.dark => t('Tối', 'Dark') };
    Widget row(IconData icon, String title, String now, VoidCallback onTap) => Panel(
      onTap: onTap,
      child: Line(icon: icon, title: title, detail: now, trailing: const Arrow()),
    );
    return PageBody(
      title: t('Tôi', 'Me'),
      children: [
        Panel(
          onTap: () => home.setEasy(!home.easy),
          child: Line(
            icon: Ic.textSize,
            title: t('Chữ lớn cho ông bà', 'Large text'),
            trailing: Switch(value: home.easy, onChanged: home.setEasy),
          ),
        ),
        row(Ic.language, t('Ngôn ngữ', 'Language'), t('Tiếng Việt', 'English'), () async {
          final v = await choose<Lang>(context, title: t('Ngôn ngữ', 'Language'), selected: lang.value, options: const [Option(Lang.vi, 'Tiếng Việt'), Option(Lang.en, 'English')]);
          if (v != null) home.setLang(v);
        }),
        row(Ic.theme, t('Màu nền', 'Appearance'), themeName(home.theme), () async {
          final v = await choose<ThemeMode>(context, title: t('Màu nền', 'Appearance'), selected: home.theme, options: [for (final m in ThemeMode.values) Option(m, themeName(m))]);
          if (v != null) home.setTheme(v);
        }),
        Heading(t('Người trong nhà', 'People')),
        for (final m in home.members) Panel(child: Line(icon: Ic.person, tint: context.c.ink3, title: '${m.name}', detail: '${m.role}')),
        const SizedBox(height: Gap.s),
        Text(
          t('Bản thử: nhà và thiết bị là dữ liệu mẫu, app chưa điều khiển thiết bị thật.', 'Trial version: the home and devices are samples, and nothing real is switched yet.'),
          style: context.type.bodyMedium!.copyWith(color: context.c.ink3),
        ),
        Align(
          alignment: Alignment.centerLeft,
          child: TextButton(onPressed: () => showLicensePage(context: context, applicationName: 'Nhà Mình'), child: Text(t('Giấy phép phần mềm', 'Licences'))),
        ),
      ],
    );
  }
}

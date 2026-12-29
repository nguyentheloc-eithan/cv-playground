import 'package:flutter/material.dart';

import '../icons.dart';
import '../model/models.dart';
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
            title: t('Chữ lớn', 'Large text'),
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
        Heading(t('Người dùng', 'Users')),
        for (final u in home.users)
          Panel(
            onTap: u.owner ? null : () => editUser(context, home, user: u),
            child: Line(icon: Ic.person, tint: context.c.ink3, title: '${u.name}', detail: u.owner ? t('Chủ nhà', 'Owner') : '${u.role.title}', trailing: u.owner ? null : const Arrow()),
          ),
        OutlinedButton(onPressed: () => editUser(context, home), child: Text(t('Thêm người dùng', 'Add a user'))),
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

/// Adds a user, or changes the name and permission of [user].
Future<void> editUser(BuildContext context, HomeStore home, {User? user}) {
  var role = user?.role ?? Role.control;
  return sheet<void>(
    context,
    (_) => StatefulBuilder(
      builder: (context, setState) => NameSheet(
        title: user == null ? t('Thêm người dùng', 'Add a user') : t('Sửa người dùng', 'Edit user'),
        name: '${user?.name ?? ''}',
        onSave: (name) {
          home.saveUser(User(id: user?.id ?? 'u${home.now().microsecondsSinceEpoch}', name: Tx.same(name), role: role));
          Navigator.pop(context);
        },
        children: [
          Text(t('Quyền', 'Permission'), style: context.type.bodyMedium!.copyWith(color: context.c.ink3)),
          for (final r in Role.values)
            Semantics(
              selected: r == role,
              child: Panel(outlined: true, chosen: r == role, onTap: () => setState(() => role = r), child: Line(title: '${r.title}', detail: '${r.detail}')),
            ),
          if (user != null)
            TextButton(
              style: TextButton.styleFrom(foregroundColor: context.c.danger),
              onPressed: () async {
                final yes = await confirmDelete(context, title: t('Xóa người dùng này?', 'Remove this user?'), detail: t('${user.name} sẽ không vào được nhà này nữa.', '${user.name} will lose access to this home.'));
                if (!yes || !context.mounted) return;
                home.removeUser(user);
                Navigator.pop(context);
              },
              child: Text(t('Xóa người dùng', 'Remove user')),
            ),
        ],
      ),
    ),
  );
}

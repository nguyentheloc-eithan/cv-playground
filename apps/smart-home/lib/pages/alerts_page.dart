import 'package:flutter/material.dart';

import '../icons.dart';
import '../model/models.dart';
import '../model/store.dart';
import '../text.dart';
import '../theme.dart';
import '../widgets/parts.dart';

class AlertsPage extends StatelessWidget {
  const AlertsPage({super.key});

  @override
  Widget build(BuildContext context) {
    final home = Home.of(context), c = context.c;
    return PageBody(
      title: t('Thông báo', 'Alerts'),
      children: [
        for (final e in home.open)
          Panel(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Line(icon: Ic.warning, tint: c.warn, title: '${e.title}', detail: '${e.detail}'),
                const SizedBox(height: Gap.l),
                OutlinedButton(onPressed: () => home.finish(e), child: Text(t('Đã xử lý', 'Dealt with'))),
              ],
            ),
          ),
        if (home.open.isEmpty) Panel(child: Line(icon: Ic.good, tint: c.good, title: t('Không còn việc nào cần xem', 'Nothing needs you'))),
        Heading(t('Trước đó', 'Earlier')),
        for (final e in home.events)
          if (e.done || e.level == Level.info)
            Panel(child: Line(title: '${e.title}', detail: '${e.detail}', trailing: Text(clock(e.time), style: context.type.bodyMedium!.copyWith(color: c.ink3)))),
      ],
    );
  }
}

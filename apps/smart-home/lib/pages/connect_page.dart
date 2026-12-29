import 'package:flutter/material.dart';

import '../icons.dart';
import '../model/hub.dart';
import '../model/models.dart';
import '../model/store.dart';
import '../text.dart';
import '../theme.dart';
import '../widgets/parts.dart';
import '../widgets/sheets.dart';

(Color, Color, IconData) fitLook(Look c, Fit f) => switch (f) {
  Fit.ready => (c.good, c.goodSoft, Ic.good),
  Fit.partial => (c.warn, c.warnSoft, Ic.work),
  Fit.none => (c.danger, c.dangerSoft, Ic.bad),
  Fit.unknown => (c.ink2, c.soft, Ic.question),
};

IconData kindIcon(String kind) => switch (kind) {
  'camera' => Ic.camera,
  'lock' => Ic.locked,
  'switch' => Ic.power,
  'light' => Ic.light,
  'meter' => Ic.flash,
  'climate' => Ic.cool,
  _ => Ic.gauge,
};

/// The book of Device Hub, read once.
final Future<HubBook> _book = HubBook.load();

AppBar _bar(BuildContext context, String title) => AppBar(
  leading: IconButton(tooltip: t('Quay lại', 'Back'), icon: const Icon(Ic.back), onPressed: () => Navigator.pop(context)),
  titleSpacing: 0,
  title: Text(title),
);

class ConnectPage extends StatelessWidget {
  const ConnectPage({required this.goHome, super.key});
  final VoidCallback goHome;

  @override
  Widget build(BuildContext context) => FutureBuilder(
    future: _book,
    builder: (context, book) => PageBody(
      title: t('Thêm thiết bị', 'Add a device'),
      children: [
        Panel(
          onTap: () async {
            if (await open<bool>(context, const ScanPage()) ?? false) goHome();
          },
          child: Line(icon: Ic.search, title: t('Thiết bị của mình', 'One of our devices'), detail: t('Tìm thiết bị ở gần', 'Look nearby'), trailing: const Arrow()),
        ),
        Panel(
          onTap: book.data == null ? null : () => open(context, CheckPage(book.data!)),
          child: Line(icon: Ic.question, title: t('Thiết bị hãng khác', 'Another maker’s device'), detail: t('Kiểm tra có dùng được không', 'Check whether it works here'), trailing: const Arrow()),
        ),
        if (book.data != null) ...[
          Heading(t('Đã kiểm tra bằng tài liệu', 'Checked from documents')),
          for (final r in book.data!.samples)
            Panel(
              onTap: () => open(context, ResultPage(r)),
              child: Line(
                icon: fitLook(context.c, r.fit).$3,
                tint: fitLook(context.c, r.fit).$1,
                title: r.name,
                detail: r.verdict,
                trailing: Text('${r.score}', style: context.type.titleMedium!.copyWith(fontFeatures: tabular)),
              ),
            ),
        ],
      ],
    ),
  );
}

/// Looks for our own devices. The two it finds are samples.
class ScanPage extends StatefulWidget {
  const ScanPage({super.key});
  @override
  State<ScanPage> createState() => _ScanPageState();
}

class _ScanPageState extends State<ScanPage> {
  bool _done = false;

  static const _nearby = [
    Device(id: 'new-switch', name: Tx('Công tắc 3 nút', '3-gang switch'), kind: Kind.relay, room: 'living', watts: 60),
    Device(id: 'new-light', name: Tx('Đèn cầu thang', 'Stair light'), kind: Kind.light, room: 'kids', watts: 12),
  ];

  @override
  void initState() {
    super.initState();
    Future<void>.delayed(const Duration(milliseconds: 1500), () {
      if (mounted) setState(() => _done = true);
    });
  }

  Future<void> _add(Device d) async {
    final home = Home.of(context);
    final r = await askPlace(context, title: t('Thêm vào nhà', 'Add to the home'), name: '${d.name}', room: d.room);
    if (r == null || !mounted) return;
    home.addDevice(d.copyWith(name: r.name == '${d.name}' ? null : Tx.same(r.name), room: r.room));
    say(context, t('Đã thêm ${r.name}', '${r.name} was added'));
    Navigator.pop(context, true);
  }

  @override
  Widget build(BuildContext context) {
    final home = Home.of(context), found = [for (final d in _nearby) if (home.device(d.id) == null) d];
    return Scaffold(
      appBar: _bar(context, t('Thiết bị ở gần', 'Nearby')),
      body: PageBody(
        children: [
          Text(t('Cắm điện cho thiết bị và để điện thoại ở gần.', 'Power the device and keep your phone close.'), style: context.type.bodyLarge!.copyWith(color: context.c.ink3)),
          if (!_done)
            Panel(
              child: Line(
                title: t('Đang tìm…', 'Looking…'),
                trailing: const SizedBox.square(dimension: 20, child: CircularProgressIndicator(strokeWidth: 2)),
              ),
            )
          else ...[
            for (final d in found) Panel(onTap: () => _add(d), child: Line(icon: iconOf(d), title: '${d.name}', detail: t('${d.kind.title} · mẫu', '${d.kind.title} · sample'), trailing: Icon(Ic.add, color: context.c.brand))),
            if (found.isEmpty) Panel(child: Line(title: t('Không còn thiết bị nào đang chờ', 'No more devices are waiting'))),
          ],
        ],
      ),
    );
  }
}

/// Type and connection in, answer out. The answer comes from the same table Device Hub uses.
class CheckPage extends StatefulWidget {
  const CheckPage(this.book, {super.key});
  final HubBook book;
  @override
  State<CheckPage> createState() => _CheckPageState();
}

class _CheckPageState extends State<CheckPage> {
  // What is sold for homes. The full table also has drones, radars and factory links.
  static const _kinds = ['sensor', 'lock', 'camera', 'light', 'switch', 'climate', 'meter'];
  static const _links = ['mqtt', 'http', 'onvif', 'rtsp', 'zigbee', 'ble', 'zwave', 'modbus_rtu', 'tcp'];
  static const _unknown = '?';
  String _kind = 'sensor', _link = 'mqtt';

  @override
  Widget build(BuildContext context) {
    final home = Home.of(context), c = context.c;
    final r = widget.book.check(_kind, _link == _unknown ? null : _link, home.devices);
    final (color, soft, icon) = fitLook(c, r.fit);
    String kindName(String id) => widget.book.kinds.firstWhere((k) => k['id'] == id)['title'] as String;
    String linkName(String id) => id == _unknown ? t('Không biết', 'I do not know') : widget.book.protocols.firstWhere((p) => p['id'] == id)['title'] as String;
    final title = switch (r.fit) {
      Fit.ready => t('Dùng được với nhà mình', 'It works with this home'),
      Fit.partial => t('Dùng được, cần làm thêm', 'It can work, with extra effort'),
      Fit.none => t('Chưa dùng được', 'It does not work yet'),
      Fit.unknown => t('Cần biết cách kết nối', 'The connection must be known'),
    };
    final why = switch (r.fit) {
      Fit.ready => t('Chỉ cần khai báo thiết bị.', 'The device only has to be set up.'),
      Fit.partial => t('Phải viết thêm phần riêng cho thiết bị này.', 'A part for this device must be written.'),
      Fit.none => t('Hệ thống chưa nói được ${r.protocol}.', 'The system does not speak ${r.protocol} yet.'),
      Fit.unknown => t('Tìm chữ Zigbee, ONVIF hoặc MQTT trên hộp hay sách hướng dẫn.', 'Look for Zigbee, ONVIF or MQTT on the box or in the manual.'),
    };
    return Scaffold(
      appBar: _bar(context, t('Thiết bị hãng khác', 'Another maker’s device')),
      body: PageBody(
        children: [
          Panel(
            child: Column(
              spacing: Gap.m,
              children: [
                SettingTile(
                  label: t('Loại', 'Type'),
                  value: kindName(_kind),
                  onTap: () async {
                    final v = await choose<String>(context, title: t('Đó là thiết bị gì?', 'What is it?'), selected: _kind, options: [for (final k in _kinds) Option(k, kindName(k), icon: kindIcon(k))]);
                    if (v != null) setState(() => _kind = v);
                  },
                ),
                SettingTile(
                  label: t('Kết nối', 'Connection'),
                  value: linkName(_link),
                  onTap: () async {
                    final v = await choose<String>(context, title: t('Kết nối bằng gì?', 'How does it connect?'), selected: _link, options: [for (final l in const [..._links, _unknown]) Option(l, linkName(l))]);
                    if (v != null) setState(() => _link = v);
                  },
                ),
              ],
            ),
          ),
          Panel(color: soft, child: Line(icon: icon, tint: color, title: title, detail: [why, if (r.need != null) t('Cần thêm: ${r.need}.', 'Also needed: ${r.need}.')].join(' '))),
          if (r.pairs.isNotEmpty && r.fit != Fit.unknown) ...[
            Heading(r.fit == Fit.none ? t('Nếu kết nối được, sẽ làm được', 'Once connected, it could') : t('Kết hợp với nhà mình', 'Together with this home')),
            for (final p in r.pairs) Panel(child: Line(icon: iconOf(p.partner), title: p.title, detail: t('Cùng ${p.partner.name}, ${'${home.room(p.partner.room).name}'.toLowerCase()}', 'With ${p.partner.name}, ${'${home.room(p.partner.room).name}'.toLowerCase()}'))),
          ],
          Text(
            [
              if (r.moves) t('Thiết bị này chuyển động hoặc đóng cắt điện, phải thử an toàn trước khi để tự chạy.', 'This device moves or switches power: test it safely before it runs on its own.'),
              t('Đây là câu trả lời nhanh. Muốn chắc chắn, Device Hub cần đọc tài liệu của hãng.', 'This is a quick answer. To be sure, Device Hub has to read the maker’s documents.'),
            ].join(' '),
            style: context.type.bodyMedium!.copyWith(color: c.ink3),
          ),
        ],
      ),
    );
  }
}

/// What Device Hub found in the documents of one device.
class ResultPage extends StatelessWidget {
  const ResultPage(this.result, {super.key});
  final HubResult result;

  @override
  Widget build(BuildContext context) {
    final c = context.c, r = result;
    final (color, soft, icon) = fitLook(c, r.fit);
    return Scaffold(
      appBar: _bar(context, r.name),
      body: PageBody(
        children: [
          Panel(
            color: soft,
            child: Line(icon: icon, tint: color, title: r.verdict, detail: [r.kind, ?r.protocol].join(', '), trailing: Text('${r.score}/100', style: context.type.titleMedium!.copyWith(fontFeatures: tabular))),
          ),
          if (r.next.isNotEmpty) Heading(t('Nên làm gì trước', 'What to do first')),
          for (final s in r.next) Panel(child: Line(title: '${s['title']}', detail: '${s['ask']}', trailing: Pill(t('lên ${s['score']}', 'to ${s['score']}'), color: c.good, background: c.goodSoft))),
          Heading(t('Điều khiển được gì', 'What can be controlled')),
          for (final f in r.functions)
            Panel(child: Line(icon: f['found'] as bool ? Ic.good : Ic.bad, tint: f['found'] as bool ? c.good : c.ink3, title: '${f['name']}', detail: f['found'] as bool ? null : t('Tài liệu không nói tới', 'Not in the documents'))),
          Text(t('Kết quả của Device Hub trên tài liệu mẫu ${r.file}. Thiết bị này không có thật.', 'Device Hub’s result for the sample document ${r.file}. The device is made up.'), style: context.type.bodyMedium!.copyWith(color: c.ink3)),
        ],
      ),
    );
  }
}

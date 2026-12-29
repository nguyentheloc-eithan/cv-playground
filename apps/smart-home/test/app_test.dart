import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:smart_home/model/hub.dart';
import 'package:smart_home/model/models.dart';
import 'package:smart_home/model/store.dart';
import 'package:smart_home/main.dart';
import 'package:smart_home/pages/device_page.dart';
import 'package:smart_home/pages/home_page.dart';
import 'package:smart_home/text.dart';
import 'package:smart_home/widgets/parts.dart';
import 'package:smart_home/widgets/sheets.dart';

class BrokenLink implements HomeLink {
  @override
  Future<void> send(Device wanted) async => throw StateError('no answer');
}

HomeStore store({HomeLink link = const DemoLink(Duration.zero), int hour = 20}) =>
    HomeStore(link: link, now: () => DateTime(2026, 12, 29, hour, 30), stepPause: Duration.zero);

void main() {
  setUp(() => lang.value = Lang.vi);

  group('home', () {
    test('a device that does not answer goes back to its old state and says so', () async {
      final home = store(link: BrokenLink());
      expect(await home.toggle(home.device('light-ceiling')!), isFalse);
      expect(home.device('light-ceiling')!.on, isTrue);
      expect(home.problem.value, contains('không trả lời'));
    });

    test('an offline device is never shown as changed', () async {
      final home = store();
      final gas = home.device('gas')!;
      expect(await home.change(gas.copyWith(on: true)), isFalse);
      expect(home.device('gas')!.on, isFalse);
    });

    test('leaving locks the door, turns lights off and never stops the pond pump', () async {
      final home = store();
      await home.toggle(home.device('front-door')!);
      await home.run(home.scenes.firstWhere((s) => s.id == 'away').acts);
      expect(home.device('front-door')!.on, isFalse);
      expect(home.device('light-ceiling')!.on, isFalse);
      expect(home.device('pond-pump')!.on, isTrue);
    });

    test('undo puts a scene back', () async {
      final home = store();
      final before = home.runScene(home.scenes.firstWhere((s) => s.id == 'sleep'));
      await Future<void>.delayed(const Duration(milliseconds: 20));
      expect(home.device('light-kitchen')!.on, isFalse);
      home.restore(before);
      await Future<void>.delayed(const Duration(milliseconds: 20));
      expect(home.device('light-kitchen')!.on, isTrue);
      expect(home.device('light-ceiling')!.level, .8);
    });

    test('scenes, events and rules only name devices that exist', () {
      final home = store();
      for (final id in [...home.scenes.expand((s) => s.acts).map((a) => a.device), ...home.groups.expand((g) => g.devices), ...home.rules.map((r) => r.act?.device ?? r.trigger.device).nonNulls, ...home.events.map((e) => e.device!), ...home.sightings.keys]) {
        expect(home.device(id), isNotNull, reason: id);
      }
    });
  });

  group('compatibility', () {
    late HubBook book;
    setUpAll(() async {
      TestWidgetsFlutterBinding.ensureInitialized();
      book = await HubBook.load();
    });

    test('the answer follows what Device Hub supports', () {
      final devices = store().devices;
      expect(book.check('sensor', 'mqtt', devices).fit, Fit.ready);
      expect(book.check('sensor', 'zigbee', devices).fit, Fit.none);
      expect(book.check('sensor', 'zigbee', devices).need, isNotNull);
      expect(book.check('sensor', 'tcp', devices).fit, Fit.partial);
      expect(book.check('sensor', null, devices).fit, Fit.unknown);
    });

    test('pairs are real devices of this home', () {
      final pairs = book.check('lock', 'http', store().devices).pairs;
      expect(pairs.map((p) => p.partner.kind), containsAll([Kind.light, Kind.camera]));
    });

    test('both languages hold the same things', () {
      final vi = [for (final s in book.samples) s.score];
      lang.value = Lang.en;
      expect([for (final s in book.samples) s.score], vi);
      expect(book.samples.first.verdict, 'Ready to integrate');
    });
  });

  group('screens', () {
    Future<HomeStore> start(WidgetTester tester, {Size size = const Size(390, 844), double text = 1, HomeStore? home}) async {
      tester.view.physicalSize = size;
      tester.view.devicePixelRatio = 1;
      tester.platformDispatcher.textScaleFactorTestValue = text;
      tester.platformDispatcher.accessibilityFeaturesTestValue = const FakeAccessibilityFeatures(disableAnimations: true);
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearAllTestValues);
      final h = home ?? store();
      await tester.pumpWidget(SmartHomeApp(store: h));
      await tester.pump(const Duration(seconds: 1));
      return h;
    }

    Future<void> tap(WidgetTester tester, Finder f) async {
      await tester.ensureVisible(f.first);
      await tester.pump(const Duration(milliseconds: 400));
      await tester.tap(f.first);
      for (var i = 0; i < 8; i++) {
        await tester.pump(const Duration(milliseconds: 100));
      }
    }

    Finder tile(HomeStore home, String id) => find.byWidgetPredicate((w) => w is DeviceTile && w.device.id == id);

    testWidgets('the switch on a card turns the device off without opening it', (tester) async {
      final home = await start(tester);
      await tap(tester, find.descendant(of: tile(home, 'light-ceiling'), matching: find.byType(Switch)));
      expect(home.device('light-ceiling')!.on, isFalse);
      expect(find.byType(DevicePage), findsNothing);
    });

    testWidgets('a group is made, switched as one, and deleted without its devices', (tester) async {
      final home = await start(tester), devices = home.devices.length;
      await tap(tester, find.text('Tạo nhóm'));
      await tester.enterText(find.byType(TextField), 'Buổi tối');
      await tester.pump(const Duration(seconds: 1));
      for (final name in ['Đèn trần', 'Điều hòa']) {
        await tap(tester, find.descendant(of: find.byType(SheetFrame), matching: find.text(name)));
      }
      await tap(tester, find.text('Lưu'));
      expect(home.groups.last.devices, {'light-ceiling', 'ac'});
      await tap(tester, find.text('Buổi tối'));
      await tap(tester, find.descendant(of: find.widgetWithText(Panel, 'Bật tắt cả nhóm'), matching: find.byType(Switch)));
      expect([home.device('light-ceiling')!.on, home.device('ac')!.on, home.device('light-kitchen')!.on], [false, false, true]);
      await tap(tester, find.byTooltip('Xóa nhóm'));
      await tap(tester, find.text('Xóa'));
      expect(home.groups.length, 1);
      expect(home.devices.length, devices);
      expect(find.byType(HomePage), findsOneWidget);
    });

    testWidgets('a user is added with a permission, changed and removed', (tester) async {
      final home = await start(tester);
      await tap(tester, find.text('Tôi'));
      await tap(tester, find.text('Thêm người dùng'));
      await tap(tester, find.text('Lưu'));
      expect(home.users.length, 1, reason: 'a name is needed');
      await tester.enterText(find.byType(TextField), 'Lan');
      await tap(tester, find.text('Chỉ xem'));
      await tap(tester, find.text('Lưu'));
      expect(home.users.last.role, Role.view);
      await tap(tester, find.text('Lan'));
      await tap(tester, find.text('Quản trị'));
      await tap(tester, find.text('Lưu'));
      expect(home.users.last.role, Role.admin);
      await tap(tester, find.text('Lan'));
      await tap(tester, find.text('Xóa người dùng'));
      await tap(tester, find.text('Xóa'));
      expect(home.users.single.owner, isTrue);
    });

    testWidgets('the temperature changes on Save and not on Cancel', (tester) async {
      final home = await start(tester);
      await tap(tester, tile(home, 'ac'));
      for (final (button, target) in [('Hủy', 26), ('Lưu', 27)]) {
        await tap(tester, find.text('Nhiệt độ').last);
        await tap(tester, find.byTooltip('Tăng'));
        await tap(tester, find.text(button));
        expect(home.device('ac')!.target, target);
      }
    });

    testWidgets('the mode is chosen from a list', (tester) async {
      final home = await start(tester);
      await tap(tester, tile(home, 'ac'));
      await tap(tester, find.text('Chế độ'));
      await tap(tester, find.text('Hút ẩm'));
      await tap(tester, find.text('Lưu'));
      expect(home.device('ac')!.mode, CoolMode.dry);
    });

    testWidgets('a warning stays until it is dealt with', (tester) async {
      final home = await start(tester);
      await tap(tester, find.text('Cảm biến gas mất kết nối'));
      await tap(tester, find.text('Đã xử lý'));
      expect(home.open, isEmpty);
      expect(find.text('Không còn việc nào cần xem'), findsOneWidget);
    });

    testWidgets('a door opens only after a second yes', (tester) async {
      final home = await start(tester);
      await tap(tester, tile(home, 'front-door'));
      await tap(tester, find.text('Mở khóa'));
      expect(home.device('front-door')!.on, isFalse);
      await tap(tester, find.descendant(of: find.byType(SheetFrame), matching: find.text('Mở khóa')));
      expect(home.device('front-door')!.on, isTrue);
    });

    testWidgets('a timer is added and deleted', (tester) async {
      final home = await start(tester), before = home.rules.length;
      await tap(tester, find.text('Hẹn giờ'));
      await tap(tester, find.text('Thêm hẹn giờ'));
      await tap(tester, find.text('Lưu'));
      expect(home.rules.length, before + 1);
      await tap(tester, find.text('Bật đèn trần'));
      await tap(tester, find.text('Xóa'));
      expect(home.rules.length, before);
    });

    testWidgets('find a device and add it', (tester) async {
      final home = await start(tester);
      await tap(tester, find.text('Thêm'));
      await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 50)));
      await tap(tester, find.text('Thiết bị của mình'));
      await tester.pump(const Duration(seconds: 2));
      await tap(tester, find.text('Công tắc 3 nút'));
      await tap(tester, find.text('Lưu'));
      expect(home.device('new-switch'), isNotNull);
      expect(find.byType(HomePage), findsOneWidget);
    });

    // Overflows are thrown as errors, so opening the pages is the check.
    for (final (name, size, text) in const [('small phone, large text', Size(320, 568), 1.5), ('phone', Size(390, 844), 1.0), ('tablet', Size(1180, 820), 1.0), ('phone on its side', Size(844, 390), 1.0)]) {
      for (final language in Lang.values) {
        testWidgets('every tab fits: $name, ${language.name}', (tester) async {
          lang.value = language;
          await start(tester, size: size, text: text);
          for (final tab in [2, 1, 3, 4, 0]) {
            final label = [t('Nhà', 'Home'), t('Hẹn giờ', 'Timers'), t('Thêm', 'Add'), t('Thông báo', 'Alerts'), t('Tôi', 'Me')][tab];
            await tester.tap(find.descendant(of: find.byType(NavigationBar), matching: find.text(label)).first);
            await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 30)));
            await tester.pump(const Duration(seconds: 1));
            for (var i = 0; i < 4; i++) {
              await tester.drag(find.byType(Scrollable).first, const Offset(0, -300), warnIfMissed: false);
              await tester.pump(const Duration(milliseconds: 100));
            }
          }
        });
      }
    }

    testWidgets('every device page fits a small phone with large text', (tester) async {
      final home = await start(tester, size: const Size(320, 568), text: 1.5);
      for (final d in home.devices) {
        open(tester.element(find.byType(HomePage)), DevicePage(d.id));
        await tester.pump();
        await tester.pump(const Duration(seconds: 1));
        expect(find.byType(DevicePage), findsOneWidget, reason: d.id);
        await tap(tester, find.byTooltip('Quay lại'));
      }
    });
  });
}

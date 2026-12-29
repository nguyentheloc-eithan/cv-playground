// Draws the app icon and writes it in every size the platforms want:  flutter test tool/icon_test.dart
import 'dart:io';
import 'dart:ui';

import 'package:flutter_test/flutter_test.dart';

/// A white house with a light in it, on the blue of the app.
void draw(Canvas c, double size) {
  c.scale(size / 100);
  c.drawRect(const Rect.fromLTWH(0, 0, 100, 100), Paint()..color = const Color(0xFF3565CC));
  final white = Paint()
    ..color = const Color(0xFFFFFFFF)
    ..strokeWidth = 7
    ..strokeJoin = StrokeJoin.round;
  final house = Path()..addPolygon(const [Offset(50, 25), Offset(75, 47), Offset(75, 74), Offset(25, 74), Offset(25, 47)], true);
  c.drawPath(house, white);
  c.drawPath(house, white..style = PaintingStyle.stroke);
  c.drawCircle(const Offset(50, 56), 9, Paint()..color = const Color(0xFF3565CC));
}

Future<void> write(String path, int size) async {
  final recorder = PictureRecorder();
  draw(Canvas(recorder), size.toDouble());
  final image = await recorder.endRecording().toImage(size, size);
  File(path).writeAsBytesSync((await image.toByteData(format: ImageByteFormat.png))!.buffer.asUint8List());
}

void main() {
  test('icons', () async {
    const ios = 'ios/Runner/Assets.xcassets/AppIcon.appiconset';
    for (final f in Directory(ios).listSync().whereType<File>().where((f) => f.path.endsWith('.png'))) {
      final m = RegExp(r'-(\d+(?:\.\d+)?)x[\d.]+@(\d)x').firstMatch(f.path)!;
      await write(f.path, (double.parse(m[1]!) * int.parse(m[2]!)).round());
    }
    for (final (folder, size) in const [('mdpi', 48), ('hdpi', 72), ('xhdpi', 96), ('xxhdpi', 144), ('xxxhdpi', 192)]) {
      await write('android/app/src/main/res/mipmap-$folder/ic_launcher.png', size);
    }
    for (final (name, size) in const [('favicon', 32), ('icons/Icon-192', 192), ('icons/Icon-512', 512), ('icons/Icon-maskable-192', 192), ('icons/Icon-maskable-512', 512)]) {
      await write('web/$name.png', size);
    }
  });
}

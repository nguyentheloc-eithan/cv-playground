import 'package:flutter/foundation.dart';

enum Lang { vi, en }

/// The language of the whole app. The root widget rebuilds when it changes.
final lang = ValueNotifier(Lang.vi);

/// A text in both languages, side by side so that neither is forgotten.
String t(String vi, String en) => lang.value == Lang.vi ? vi : en;

/// A stored text, such as the name of a device. What a person typed is the same in both languages.
class Tx {
  const Tx(this.vi, this.en);
  const Tx.same(String text) : vi = text, en = text;
  final String vi, en;
  @override
  String toString() => t(vi, en);
}

String number(num value, [int digits = 1]) {
  var text = value.toStringAsFixed(digits);
  if (text.contains('.')) text = text.replaceFirst(RegExp(r'\.?0+$'), '');
  return lang.value == Lang.vi ? text.replaceAll('.', ',') : text;
}

String clock(DateTime time) => '${time.hour.toString().padLeft(2, '0')}:${time.minute.toString().padLeft(2, '0')}';

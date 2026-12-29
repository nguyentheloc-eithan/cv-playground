import 'dart:convert';

import 'package:flutter/services.dart';

import '../text.dart';
import 'models.dart';

typedef Json = Map<String, dynamic>;

/// What Device Hub knows, exported by tool/export_hub.py. Nothing here talks to a device.
class HubBook {
  HubBook(Json json) : _vi = json['vi'] as Json, _en = json['en'] as Json;
  final Json _vi, _en;
  Json get _now => lang.value == Lang.vi ? _vi : _en;

  static Future<HubBook> load() async => HubBook(jsonDecode(await rootBundle.loadString('assets/hub/hub.json')) as Json);

  List<Json> _list(String key) => (_now[key] as List).cast<Json>();
  List<Json> get kinds => _list('kinds');
  List<Json> get protocols => _list('protocols');
  List<HubResult> get samples => [for (final s in _list('samples')) HubResult(s)];

  /// A first answer from the type and the connection alone. A score in percent needs the documents, so none is given.
  QuickCheck check(String kind, String? protocol, List<Device> home) {
    final p = protocol == null ? null : protocols.firstWhere((p) => p['id'] == protocol);
    final fit = switch (p?['support']) { 'ready' => Fit.ready, 'partial' => Fit.partial, 'none' => Fit.none, _ => Fit.unknown };
    final pairs = <Pairing>[];
    for (final s in _list('scenes')) {
      final when = (s['when'] as Json)['kind'], then = (s['then'] as Json)['kind'];
      final other = when == kind ? then : then == kind ? when : null;
      if (other == null) continue;
      final partner = home.where((d) => d.kind.hub == other).firstOrNull;
      if (partner != null) pairs.add(Pairing(s['title'] as String, partner, s['note'] as String?));
    }
    final k = kinds.firstWhere((k) => k['id'] == kind);
    return QuickCheck(
      fit: fit,
      kind: k['title'] as String,
      protocol: p?['title'] as String?,
      need: p?['need'] as String?,
      moves: k['moves'] as bool,
      functions: (k['capabilities'] as List).cast<String>(),
      pairs: pairs,
    );
  }
}

enum Fit { ready, partial, none, unknown }

class Pairing {
  const Pairing(this.title, this.partner, this.note);
  final String title;
  final Device partner;
  final String? note;
}

class QuickCheck {
  const QuickCheck({required this.fit, required this.kind, required this.protocol, required this.need, required this.moves, required this.functions, required this.pairs});
  final Fit fit;
  final String kind;
  final String? protocol, need;
  final bool moves;
  final List<String> functions;
  final List<Pairing> pairs;
}

/// One assessed device, in the words of Device Hub.
class HubResult {
  HubResult(this.json);
  final Json json;
  String get file => json['file'] as String;
  String get name => json['name'] as String;
  int get score => json['score'] as int;
  String get verdict => json['verdict'] as String;
  String get kind => json['kind_title'] as String;
  String? get protocol => json['protocol_title'] as String?;
  int get documents => json['document_score'] as int;
  int get platform => json['platform_score'] as int;
  Fit get fit => switch (json['level']) { 'ready' => Fit.ready, 'possible' || 'risky' => Fit.partial, _ => Fit.unknown };
  List<Json> get next => (json['next'] as List).cast<Json>();
  List<Json> get functions => (json['capabilities'] as List).cast<Json>();
}

import 'package:flutter/material.dart';

import 'api.dart';

const _events = <String, (String, IconData)>{
  'person_fall': ('Có người té ngã', Icons.personal_injury),
  'person_fall_pond': ('Có người té gần mép ao', Icons.personal_injury),
  'child_near_water': ('Trẻ em ở gần mặt nước', Icons.child_care),
  'person_at_edge': ('Có người ở sát mép nước', Icons.directions_walk),
  'person_vanished': ('Người biến mất ở mép nước', Icons.person_off),
  'person_down': ('Có người nằm cạnh ao', Icons.personal_injury),
  'water_not_found': ('Không nhận ra mặt nước', Icons.visibility_off),
  'person_in_water': ('Có người rơi xuống ao', Icons.pool),
  'struggle_in_water': ('Có thể có người đang vùng vẫy dưới nước', Icons.pool),
  'water_rough': ('Mặt ao động mạnh bất thường', Icons.waves),
  'unknown_in_water': ('Vật lớn rơi xuống ao, có thể là người', Icons.warning_rounded),
  'animal_in_water': ('Động vật rơi xuống ao', Icons.pets),
  'object_in_water': ('Có vật rơi xuống ao', Icons.water_drop),
  'fish_out': ('Cá nhảy ra ngoài', Icons.arrow_outward),
  'camera_offline': ('Mất kết nối camera', Icons.videocam_off),
  'camera_frozen': ('Hình camera bị đứng', Icons.videocam_off),
  'camera_covered': ('Camera bị che hoặc quá tối', Icons.visibility_off),
  'engine_offline': ('Bộ nhận diện không chạy', Icons.memory),
  'test': ('Báo động thử', Icons.notifications_active),
};

const _classes = {'bird': 'chim', 'cat': 'mèo', 'dog': 'chó', 'sports ball': 'bóng', 'bottle': 'chai'};

String _title(String type, String? thing) =>
    '${_events[type]?.$1 ?? type}${thing == null ? '' : ' (${_classes[thing] ?? thing})'}';

String shortTitle(PondEvent e) => _title(e.type, e.objectClass);
String eventTitle(PondEvent e) => '${shortTitle(e)}${e.video == null ? '' : ' trong video ${e.video}'}';
String videoEventTitle(VideoEvent e) => _title(e.type, e.objectClass);

String minutes(Duration d) => '${d.inMinutes}:${_two(d.inSeconds % 60)}';

IconData eventIcon(PondEvent e) => _events[e.type]?.$2 ?? Icons.info;

String problemText(String problem) => _events[problem]?.$1 ?? problem;

String _two(int n) => n.toString().padLeft(2, '0');

String clock(DateTime t) {
  final now = DateTime.now();
  final time = '${_two(t.hour)}:${_two(t.minute)}:${_two(t.second)}';
  final today = t.year == now.year && t.month == now.month && t.day == now.day;
  return today ? 'Hôm nay $time' : '${_two(t.day)}/${_two(t.month)}/${t.year} $time';
}

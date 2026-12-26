import 'dart:async';
import 'dart:typed_data';

import 'package:flutter/material.dart';

import 'api.dart';

/// A picture that is fetched again every second. Shows `instead` while there is none.
class MovingPicture extends StatefulWidget {
  const MovingPicture({super.key, required this.api, required this.path, this.instead});
  final Api api;
  final String path;
  final String? instead;

  @override
  State<MovingPicture> createState() => _MovingPictureState();
}

class _MovingPictureState extends State<MovingPicture> {
  Uint8List? _picture;
  Timer? _next;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final instead = widget.instead;
    var found = await widget.api.picture(widget.path);
    if (found == null && _picture == null && instead != null) found = await widget.api.picture(instead);
    if (!mounted) return;
    if (found != null) setState(() => _picture = found);
    _next = Timer(const Duration(seconds: 1), _load);
  }

  @override
  void dispose() {
    _next?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => _picture == null
      ? const SizedBox.shrink()
      : Image.memory(_picture!, gaplessPlayback: true, semanticLabel: 'Hình mới nhất');
}

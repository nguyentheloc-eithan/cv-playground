import 'package:flutter/material.dart';

import 'home.dart';
import 'login.dart';
import 'theme.dart';

void main() => runApp(const EntryGuardApp());

class EntryGuardApp extends StatelessWidget {
  const EntryGuardApp({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'Entry Guard',
    debugShowCheckedModeBanner: false,
    theme: solavisTheme(),
    home: LoginScreen(
      onSignedIn: (context, api) => Navigator.of(context).pushReplacement(
        MaterialPageRoute<void>(builder: (_) => HomeScreen(api: api)),
      ),
    ),
  );
}

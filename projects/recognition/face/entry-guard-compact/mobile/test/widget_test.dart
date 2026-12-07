import 'package:entry_guard_mobile/login.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('login screen shows the sign-in form', (tester) async {
    await tester.pumpWidget(
      MaterialApp(home: LoginScreen(onSignedIn: (_, _) {})),
    );
    expect(find.text('Sign in'), findsOneWidget);
    expect(find.byType(TextField), findsNWidgets(3));
  });
}

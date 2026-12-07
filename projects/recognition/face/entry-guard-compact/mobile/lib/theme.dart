import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

/// Solavis tokens. Colors and radii are defined only here.
abstract final class Sv {
  static const bg = Color(0xFFF4F6FB);
  static const surface = Color(0xFFFFFFFF);
  static const surfaceMuted = Color(0xFFF8F9FC);
  static const borderInput = Color(0xFF8A93A5);

  static const text = Color(0xFF111827);
  static const textSecondary = Color(0xFF525C6E);
  static const textMuted = Color(0xFF6B7385);

  static const primary = Color(0xFFD4A017);
  static const primaryText = Color(0xFF8A6300);
  static const primarySoft = Color(0xFFFDF6E3);

  static const success = Color(0xFF15803D);
  static const successSoft = Color(0xFFE9F7EF);
  static const warning = Color(0xFFB45309);
  static const warningSoft = Color(0xFFFEF4E4);
  static const danger = Color(0xFFB91C1C);
  static const dangerSoft = Color(0xFFFDEDED);
  static const dangerSolid = Color(0xFFDC2626);

  static const radiusMd = 10.0;
  static const radiusXl = 16.0;

  static const cardShadow = [
    BoxShadow(color: Color(0x0A101828), offset: Offset(0, 1), blurRadius: 2),
    BoxShadow(color: Color(0x0F101828), offset: Offset(0, 4), blurRadius: 16),
  ];

  static const tabular = [FontFeature.tabularFigures()];
}

ThemeData solavisTheme() {
  final md = RoundedRectangleBorder(
    borderRadius: BorderRadius.circular(Sv.radiusMd),
  );
  OutlineInputBorder input(Color color) => OutlineInputBorder(
    borderRadius: BorderRadius.circular(Sv.radiusMd),
    borderSide: BorderSide(color: color),
  );

  final base = ThemeData(
    colorScheme: ColorScheme.fromSeed(seedColor: Sv.primary).copyWith(
      primary: Sv.primary,
      onPrimary: Sv.text,
      secondaryContainer: Sv.primarySoft,
      onSecondaryContainer: Sv.primaryText,
      surface: Sv.surface,
      onSurface: Sv.text,
      error: Sv.dangerSolid,
    ),
    scaffoldBackgroundColor: Sv.bg,
  );

  return base.copyWith(
    textTheme: GoogleFonts.interTextTheme(
      base.textTheme,
    ).apply(bodyColor: Sv.text, displayColor: Sv.text),
    appBarTheme: AppBarTheme(
      backgroundColor: Sv.bg,
      surfaceTintColor: Colors.transparent,
      titleTextStyle: GoogleFonts.inter(
        fontSize: 24,
        fontWeight: FontWeight.w600,
        color: Sv.text,
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: Sv.surface,
      contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      enabledBorder: input(Sv.borderInput),
      focusedBorder: input(Sv.primaryText),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(shape: md, minimumSize: const Size(64, 40)),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        shape: md,
        foregroundColor: Sv.text,
        minimumSize: const Size(64, 40),
      ),
    ),
    navigationBarTheme: const NavigationBarThemeData(
      backgroundColor: Sv.surface,
      indicatorColor: Sv.primarySoft,
    ),
  );
}

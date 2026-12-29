import 'package:flutter/material.dart';

/// Spacing on a 4 px grid, and the two corner sizes of the app.
abstract final class Gap {
  static const xs = 4.0, s = 8.0, m = 12.0, l = 16.0, xl = 24.0, xxl = 32.0;
}

abstract final class Corner {
  static const control = 10.0, card = 14.0, sheet = 20.0;
}

abstract final class Motion {
  static const fast = Duration(milliseconds: 150), normal = Duration(milliseconds: 250);
}

const tabular = [FontFeature.tabularFigures()];

/// Colours by role: warm grey behind white cards, and one blue for everything that can be pressed or is on.
class Look extends ThemeExtension<Look> {
  const Look({
    required this.canvas,
    required this.surface,
    required this.soft,
    required this.stroke,
    required this.ink,
    required this.ink2,
    required this.ink3,
    required this.brand,
    required this.onBrand,
    required this.brandSoft,
    required this.warm,
    required this.good,
    required this.goodSoft,
    required this.warn,
    required this.warnSoft,
    required this.danger,
    required this.onDanger,
    required this.dangerSoft,
  });

  final Color canvas, surface, soft, stroke, ink, ink2, ink3, brand, onBrand, brandSoft, warm;
  final Color good, goodSoft, warn, warnSoft, danger, onDanger, dangerSoft;

  static const light = Look(
    canvas: Color(0xFFF0EFEB),
    surface: Color(0xFFFFFFFF),
    soft: Color(0xFFF0EFEB),
    stroke: Color(0xFFE3E2DD),
    ink: Color(0xFF15171A),
    ink2: Color(0xFF45474A),
    ink3: Color(0xFF66686A),
    brand: Color(0xFF3565CC),
    onBrand: Color(0xFFFFFFFF),
    brandSoft: Color(0xFFF0F5FE),
    warm: Color(0xFFC9761A),
    good: Color(0xFF1E7040),
    goodSoft: Color(0xFFE3F2E8),
    warn: Color(0xFF8F4700),
    warnSoft: Color(0xFFFDF0E3),
    danger: Color(0xFFB3261E),
    onDanger: Color(0xFFFFFFFF),
    dangerSoft: Color(0xFFFBE9E7),
  );

  static const dark = Look(
    canvas: Color(0xFF121315),
    surface: Color(0xFF1C1E21),
    soft: Color(0xFF292B2F),
    stroke: Color(0xFF35383D),
    ink: Color(0xFFF2F2F0),
    ink2: Color(0xFFC9CBCD),
    ink3: Color(0xFF9DA0A4),
    brand: Color(0xFF85ABFF),
    onBrand: Color(0xFF0B1B3D),
    brandSoft: Color(0xFF1E2A44),
    warm: Color(0xFFF0A850),
    good: Color(0xFF7CD69A),
    goodSoft: Color(0xFF17352A),
    warn: Color(0xFFFFB27A),
    warnSoft: Color(0xFF3B2716),
    danger: Color(0xFFFF9C94),
    onDanger: Color(0xFF3B0907),
    dangerSoft: Color(0xFF43201F),
  );

  @override
  Look copyWith() => this;

  @override
  Look lerp(Look? other, double t) => t < 0.5 ? this : other ?? this;
}

extension LookOf on BuildContext {
  Look get c => Theme.of(this).extension<Look>()!;
  TextTheme get type => Theme.of(this).textTheme;
}

ThemeData buildTheme(Brightness brightness) {
  final c = brightness == Brightness.dark ? Look.dark : Look.light;
  TextStyle text(double size, double line, FontWeight weight, [Color? color]) => TextStyle(
    fontFamily: 'Be Vietnam Pro',
    fontSize: size,
    height: line / size,
    fontWeight: weight,
    color: color ?? c.ink,
    letterSpacing: 0,
  );
  final type = TextTheme(
    displaySmall: text(40, 52, FontWeight.w500),
    headlineMedium: text(28, 36, FontWeight.w500),
    headlineSmall: text(24, 32, FontWeight.w500),
    titleLarge: text(20, 28, FontWeight.w500),
    titleMedium: text(16, 22, FontWeight.w500),
    titleSmall: text(14, 20, FontWeight.w500),
    bodyLarge: text(16, 24, FontWeight.w400),
    bodyMedium: text(14, 20, FontWeight.w400),
    bodySmall: text(12, 16, FontWeight.w400, c.ink3),
    labelLarge: text(15, 20, FontWeight.w500),
    labelMedium: text(12, 16, FontWeight.w600),
    labelSmall: text(12, 16, FontWeight.w500),
  );
  final control = RoundedRectangleBorder(borderRadius: BorderRadius.circular(Corner.control));
  OutlineInputBorder line(Color color, [double width = 1]) =>
      OutlineInputBorder(borderRadius: BorderRadius.circular(Corner.control), borderSide: BorderSide(color: color, width: width));
  return ThemeData(
    brightness: brightness,
    fontFamily: 'Be Vietnam Pro',
    extensions: [c],
    scaffoldBackgroundColor: c.canvas,
    textTheme: type,
    colorScheme: ColorScheme.fromSeed(seedColor: c.brand, brightness: brightness).copyWith(
      primary: c.brand,
      onPrimary: c.onBrand,
      surface: c.surface,
      onSurface: c.ink,
      onSurfaceVariant: c.ink2,
      outline: c.ink3,
      outlineVariant: c.stroke,
      error: c.danger,
      onError: c.onDanger,
    ),
    dividerTheme: DividerThemeData(color: c.stroke, thickness: 1, space: 1),
    appBarTheme: AppBarTheme(
      backgroundColor: c.canvas,
      foregroundColor: c.ink,
      surfaceTintColor: Colors.transparent,
      centerTitle: false,
      scrolledUnderElevation: 0,
      titleTextStyle: type.titleLarge,
    ),
    navigationBarTheme: NavigationBarThemeData(
      height: 68,
      backgroundColor: c.surface,
      surfaceTintColor: Colors.transparent,
      indicatorColor: Colors.transparent,
      overlayColor: const WidgetStatePropertyAll(Colors.transparent),
      iconTheme: WidgetStateProperty.resolveWith((s) => IconThemeData(color: s.contains(WidgetState.selected) ? c.brand : c.ink3)),
      labelTextStyle: WidgetStateProperty.resolveWith(
        (s) => s.contains(WidgetState.selected) ? type.labelMedium!.copyWith(color: c.brand) : type.labelSmall!.copyWith(color: c.ink3),
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(shape: control, minimumSize: const Size(64, 48), textStyle: type.labelLarge),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        shape: control,
        foregroundColor: c.brand,
        side: BorderSide(color: c.brand),
        backgroundColor: c.surface,
        minimumSize: const Size(64, 48),
        textStyle: type.labelLarge,
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(shape: control, foregroundColor: c.brand, minimumSize: const Size(48, 48), textStyle: type.labelLarge),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: c.surface,
      contentPadding: const EdgeInsets.symmetric(horizontal: Gap.m, vertical: Gap.m),
      enabledBorder: line(c.stroke),
      focusedBorder: line(c.brand, 2),
      labelStyle: type.bodyMedium!.copyWith(color: c.ink3),
    ),
    bottomSheetTheme: BottomSheetThemeData(
      backgroundColor: c.surface,
      surfaceTintColor: Colors.transparent,
      constraints: const BoxConstraints(maxWidth: 640),
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(Corner.sheet))),
    ),
    snackBarTheme: SnackBarThemeData(
      behavior: SnackBarBehavior.floating,
      backgroundColor: c.ink,
      contentTextStyle: type.bodyMedium!.copyWith(color: c.canvas),
      actionTextColor: brightness == Brightness.dark ? Look.light.brand : Look.dark.brand,
      shape: control,
    ),
    sliderTheme: SliderThemeData(
      trackHeight: 6,
      activeTrackColor: c.brand,
      inactiveTrackColor: c.stroke,
      thumbColor: c.brand,
      tickMarkShape: SliderTickMarkShape.noTickMark,
      overlayShape: const RoundSliderOverlayShape(overlayRadius: 20),
    ),
    switchTheme: SwitchThemeData(
      trackColor: WidgetStateProperty.resolveWith((s) => s.contains(WidgetState.selected) ? c.brand : c.ink3.withValues(alpha: .7)),
      thumbColor: WidgetStateProperty.resolveWith((s) => s.contains(WidgetState.selected) ? c.onBrand : c.surface),
      trackOutlineColor: const WidgetStatePropertyAll(Colors.transparent),
    ),
  );
}

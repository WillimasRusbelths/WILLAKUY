import 'package:flutter/material.dart';

abstract final class WillakuyColors {
  static const navy = Color(0xFF142D49);
  static const steel = Color(0xFF2F6288);
  static const background = Color(0xFFF3F5F7);
  static const ink = Color(0xFF202C39);
  static const muted = Color(0xFF526171);
  static const pale = Color(0xFFE8EEF4);
  static const line = Color(0xFFD9E0E7);
}

ThemeData willakuyTheme() {
  final scheme = ColorScheme.fromSeed(
    seedColor: WillakuyColors.navy,
    primary: WillakuyColors.navy,
    secondary: WillakuyColors.steel,
    surface: Colors.white,
    onSurface: WillakuyColors.ink,
    onSurfaceVariant: WillakuyColors.muted,
    outline: WillakuyColors.muted,
    outlineVariant: WillakuyColors.line,
  );
  final base = ThemeData(
    useMaterial3: true,
    fontFamily: 'RobotoLocal',
    colorScheme: scheme,
    scaffoldBackgroundColor: WillakuyColors.background,
  );
  return base.copyWith(
    textTheme: base.textTheme.apply(
      bodyColor: WillakuyColors.ink,
      displayColor: WillakuyColors.navy,
    ),
    appBarTheme: const AppBarTheme(
      backgroundColor: Colors.white,
      foregroundColor: WillakuyColors.navy,
      surfaceTintColor: Colors.transparent,
    ),
    dividerTheme: const DividerThemeData(
      color: WillakuyColors.line,
      thickness: 1,
    ),
    cardTheme: CardThemeData(
      color: Colors.white,
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: const BorderSide(color: WillakuyColors.line),
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        minimumSize: const Size(48, 48),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        minimumSize: const Size(48, 48),
        side: const BorderSide(color: WillakuyColors.line),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: Colors.white,
      contentPadding: const EdgeInsets.symmetric(horizontal: 20, vertical: 20),
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(16)),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(16),
        borderSide: const BorderSide(color: WillakuyColors.line),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(16),
        borderSide: const BorderSide(color: WillakuyColors.steel, width: 2),
      ),
    ),
  );
}

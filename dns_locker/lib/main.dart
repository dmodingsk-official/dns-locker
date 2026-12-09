import 'package:flutter/material.dart';
import 'features/lock/home_screen.dart';
import 'features/special_modes/snow_overlay.dart';
import 'features/special_modes/special_codes.dart';

void main() {
  runApp(const DnsLockerApp());
}

class DnsLockerApp extends StatefulWidget {
  const DnsLockerApp({super.key});

  @override
  State<DnsLockerApp> createState() => _DnsLockerAppState();
}

class _DnsLockerAppState extends State<DnsLockerApp> {
  ThemeMode _themeMode = ThemeMode.dark;
  String _lang = 'sk';
  String _commandText = '';

  @override
  Widget build(BuildContext context) {
    final bool snowActive = CommandFieldRules.isSnowActiveFromField(_commandText);

    return MaterialApp(
      title: 'DNS Locker',
      debugShowCheckedModeBanner: false,
      themeMode: _themeMode,
      theme: ThemeData(
        useMaterial3: true,
        colorSchemeSeed: const Color(0xFF6D28D9),
        brightness: Brightness.light,
      ),
      darkTheme: ThemeData(
        useMaterial3: true,
        colorSchemeSeed: const Color(0xFF8B5CF6),
        brightness: Brightness.dark,
      ),
      builder: (context, child) => SnowOverlay(
        enabled: snowActive,
        child: child ?? const SizedBox.shrink(),
      ),
      home: HomeScreen(
        lang: _lang,
        isDark: _themeMode == ThemeMode.dark,
        commandText: _commandText,
        onThemeChanged: (val) => setState(() => _themeMode = val ? ThemeMode.dark : ThemeMode.light),
        onLanguageChanged: (val) => setState(() => _lang = val),
        onCommandTextChanged: (val) => setState(() => _commandText = val),
      ),
    );
  }
}

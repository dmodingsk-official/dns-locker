import 'package:flutter/material.dart';
import 'obrazovky/hlavna.dart';

void main() {
  runApp(const AplikaciaDnsLocker());
}

class AplikaciaDnsLocker extends StatefulWidget {
  const AplikaciaDnsLocker({super.key});

  @override
  State<AplikaciaDnsLocker> createState() => _AplikaciaDnsLockerState();
}

class _AplikaciaDnsLockerState extends State<AplikaciaDnsLocker> {
  String _jazyk = 'sk';
  bool _tmavyRezim = true;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'DNS Locker',
      themeMode: _tmavyRezim ? ThemeMode.dark : ThemeMode.light,
      theme: ThemeData(
        colorSchemeSeed: Colors.blue,
        brightness: Brightness.light,
        useMaterial3: true,
      ),
      darkTheme: ThemeData(
        colorSchemeSeed: Colors.blue,
        brightness: Brightness.dark,
        useMaterial3: true,
      ),
      home: ObrazovkaHlavna(
        jazyk: _jazyk,
        tmavyRezim: _tmavyRezim,
        priZmeneJazyka: (v) => setState(() => _jazyk = v),
        priZmeneTemy: (v) => setState(() => _tmavyRezim = v),
      ),
    );
  }
}

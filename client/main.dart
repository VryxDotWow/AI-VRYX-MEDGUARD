import 'package:flutter/material.dart';
import 'screens/medicine_check_screen.dart';

void main() => runApp(const MedGuardApp());

class MedGuardApp extends StatelessWidget {
  const MedGuardApp({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'MedGuard AI',
    debugShowCheckedModeBanner: false,
    theme: ThemeData(
      useMaterial3: true,
      scaffoldBackgroundColor: const Color(0xFFF36AAB),
      colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF087E9B)),
      textTheme: const TextTheme(
        titleLarge: TextStyle(color: Colors.black, fontWeight: FontWeight.w800),
        titleMedium: TextStyle(color: Colors.black, fontWeight: FontWeight.w700),
        bodyLarge: TextStyle(color: Colors.black),
        bodyMedium: TextStyle(color: Colors.black),
        bodySmall: TextStyle(color: Colors.black87),
      ),
    ),
    home: const MedicineCheckScreen(),
  );
}

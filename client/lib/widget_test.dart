import 'package:flutter_test/flutter_test.dart';
import 'package:medguard_ai/main.dart';

void main() {
  testWidgets('MedGuard screen renders', (tester) async {
    await tester.pumpWidget(const MedGuardApp());
    expect(find.text('MedGuard AI'), findsOneWidget);
    expect(find.text('Medicine Side Effect Check'), findsOneWidget);
  });
}

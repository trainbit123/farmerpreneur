import 'package:flutter_test/flutter_test.dart';

import 'package:farpreneur/main.dart';

void main() {
  testWidgets('FARPRENEUR displays 5 primary rural navigation tabs', (tester) async {
    await tester.pumpWidget(const FarpreneurApp());
    await tester.pumpAndSettle();

    expect(find.text('Home'), findsOneWidget);
    expect(find.text('My Farm'), findsOneWidget);
    expect(find.text('Marketplace'), findsOneWidget);
    expect(find.text('Community'), findsOneWidget);
    expect(find.text('Assistant'), findsOneWidget);
  });
}

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:madrasati_admin/card_geometry.dart';

void main() {
  test('accepts independent corner radii and rejects malformed dimensions', () {
    CardGeometry.validate({'type': 'custom', 'width': 160, 'bottomEnd': 40});
    expect(
      () => CardGeometry.validate({'type': 'square', 'width': double.infinity}),
      throwsFormatException,
    );
  });

  testWidgets('a circular card remains square within a short slot', (tester) async {
    await tester.pumpWidget(MaterialApp(
      home: Center(
        child: SizedBox(
          width: 200,
          height: 120,
          child: CardGeometry.wrap(
            {'geometry': {'type': 'circle', 'width': 180}},
            const Text('بطاقة'),
          ),
        ),
      ),
    ));
    final circle = find.byWidgetPredicate(
      (widget) => widget is Material && widget.shape is CircleBorder,
    );
    expect(tester.getSize(circle), const Size(120, 120));
  });
}

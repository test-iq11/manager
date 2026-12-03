import 'dart:math' as math;

import 'package:flutter/material.dart';

class CardGeometry {
  static const labels = {
    'rectangle': 'مستطيلة', 'square': 'مربعة',
    'circle': 'دائرية', 'custom': 'شكل مخصص',
  };
  static const corners = ['topStart', 'topEnd', 'bottomStart', 'bottomEnd'];

  static void validate(Object? raw) {
    if (raw == null) return;
    if (raw is! Map || !labels.containsKey(raw['type'])) {
      throw const FormatException('شكل البطاقة غير صالح');
    }
    for (final entry in raw.entries) {
      if (entry.key == 'type') continue;
      final limits = switch (entry.key) {
        'width' => (96, 600), 'height' => (80, 400), _ => (0, 100),
      };
      final n = entry.value;
      if ((!corners.contains(entry.key) && !['width','height'].contains(entry.key)) ||
          n is! num || !n.isFinite || n < limits.$1 || n > limits.$2) {
        throw const FormatException('قياسات البطاقة غير صالحة');
      }
    }
  }

  static Widget wrap(Map card, Widget child) {
    final g = card['geometry'];
    if (g is! Map) return child;
    final type = g['type'];
    Radius radius(String corner) => Radius.circular((g[corner] as num? ?? 16).toDouble());
    return LayoutBuilder(builder: (context, constraints) {
      final equalSides = type == 'circle' || type == 'square';
      final availableWidth = equalSides
          ? math.min(constraints.maxWidth, constraints.maxHeight)
          : constraints.maxWidth;
      final width = math.min(availableWidth, (g['width'] as num? ?? 180).toDouble());
      final height = equalSides
          ? width
          : math.min(constraints.maxHeight, (g['height'] as num? ?? 112).toDouble());
      final shape = type == 'circle' ? const CircleBorder() : RoundedRectangleBorder(
        borderRadius: type == 'custom' ? BorderRadiusDirectional.only(
          topStart: radius('topStart'), topEnd: radius('topEnd'),
          bottomStart: radius('bottomStart'), bottomEnd: radius('bottomEnd'),
        ) : BorderRadius.circular(type == 'square' ? 0 : 12),
      );
      return Align(alignment: AlignmentDirectional.centerStart, widthFactor: 1, heightFactor: 1,
        child: SizedBox(width: width, height: height, child: Material(
          shape: shape, clipBehavior: Clip.antiAlias,
          color: Theme.of(context).colorScheme.surfaceContainerHighest,
          child: Padding(padding: EdgeInsets.all(type == 'circle' ? width * .15 : 0),
            child: Center(child: FittedBox(fit: BoxFit.scaleDown,
              child: SizedBox(width: type == 'circle' ? width * .70 : width, child: child)))),
        )));
    });
  }
}

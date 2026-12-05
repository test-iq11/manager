import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:madrasati_cards/native_element.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shared_preferences_platform_interface/in_memory_shared_preferences_async.dart';
import 'package:shared_preferences_platform_interface/shared_preferences_async_platform_interface.dart';

import '../lib/appearance_design.dart';
import '../lib/design_contract.dart';
import '../lib/main.dart';
import '../lib/manager_directory.dart';
import '../lib/native_preview/native_site_catalog.dart';
import '../lib/preview_mosaic_home.dart';
import '../lib/studio.dart';

void main() {
  setUp(() {
    SharedPreferencesAsyncPlatform.instance =
        InMemorySharedPreferencesAsync.empty();
    FlutterSecureStorage.setMockInitialValues({});
  });

  testWidgets(
    'manager search opens the real tool, saves and finds its new title',
    (t) async {
      await t.pumpWidget(const AdminApp());
      await t.pumpAndSettle();
      await t.tap(find.text('بحث في التطبيق'));
      await t.pumpAndSettle();
      await t.enterText(find.byType(TextField), 'سجلي الحضور');
      await t.pumpAndSettle();
      await t.tap(
        find.byKey(const ValueKey((ManagerKind.tool, 'records', '1'))),
      );
      await t.pumpAndSettle();
      expect(find.byKey(const ValueKey('control-1')), findsOneWidget);
      await t.enterText(find.byType(TextFormField), 'متابعة غياب الصف');
      await t.tap(find.text('حفظ الوظائف في المسودة'));
      await t.pumpAndSettle();
      final prefs = SharedPreferencesAsync();
      final value = jsonDecode(
        (await prefs.getString('studio_v2_test-iq11/Madrasati'))!,
      );
      expect(
        value['sections']['records']['functions']['1']['label'],
        'متابعة غياب الصف',
      );
      await t.binding.handlePopRoute();
      await t.pumpAndSettle();
      await t.tap(find.text('بحث في التطبيق'));
      await t.pumpAndSettle();
      await t.enterText(find.byType(TextField), 'متابعة غياب الصف');
      await t.pumpAndSettle();
      expect(
        find.byKey(const ValueKey((ManagerKind.tool, 'records', '1'))),
        findsOneWidget,
      );
      await t.pumpWidget(const SizedBox.shrink());
      await t.pumpAndSettle();
    },
  );

  testWidgets(
    'search selects a specific native text and saves its replacement',
    (t) async {
      final id = nativeSiteCatalog.keys.firstWhere(
        (id) => id.startsWith('native/questions/text/'),
      );
      await t.pumpWidget(const AdminApp());
      await t.pumpAndSettle();
      await t.tap(find.text('بحث في التطبيق'));
      await t.pumpAndSettle();
      await t.enterText(find.byType(TextField), id);
      await t.pumpAndSettle();
      await t.tap(find.byKey(ValueKey((ManagerKind.element, 'questions', id))));
      await t.pumpAndSettle();
      final field = find.byKey(ValueKey('native-label-' + id));
      await t.ensureVisible(field);
      await t.enterText(field, 'العنوان المحدّث');
      await t.tap(find.text('تطبيق خصائص العنصر'));
      await t.pumpAndSettle();
      await t.tap(find.text('حفظ تصميم القسم في المسودة'));
      await t.pumpAndSettle();
      final doc = jsonDecode(
        (await SharedPreferencesAsync().getString(
          'studio_v2_test-iq11/Madrasati',
        ))!,
      );
      expect(doc['elementAppearance'][id]['labelText'], 'العنوان المحدّث');
      await t.pumpWidget(const SizedBox.shrink());
      await t.pumpAndSettle();
    },
  );

  testWidgets('leaving an unreadable studio never overwrites the saved draft', (
    t,
  ) async {
    final prefs = SharedPreferencesAsync();
    const key = 'studio_v2_test/school';
    await prefs.setString(key, '{damaged');
    await t.pumpWidget(
      const ManagerMaterialApp(
        dark: false,
        home: StudioPage(
          mode: 'design',
          repo: 'test/school',
          branch: 'main',
          token: '',
          modules: [],
        ),
      ),
    );
    await t.pumpAndSettle();
    expect(find.textContaining('تعذر استعادة المسودة'), findsOneWidget);
    await t.pumpWidget(const SizedBox.shrink());
    await t.pumpAndSettle();
    expect(await prefs.getString(key), '{damaged');
  });

  test('every registered element fits in a single saved design', () {
    final controller = NativeElementController(
      {},
      onChanged: AppearanceDesign.readElements,
    );
    addTearDown(controller.dispose);
    final style = {
      'background': '#345678',
      'foreground': '#123456',
      'radius': 12,
      'border': '#ABCDEF',
      'shadow': '#142536',
      'offset': 6,
      'blur': 14,
      'margin': 8,
      'iconSize': 24,
      'gradient': '#887766',
      'angle': 120,
      'borderWidth': 3,
      'font': 16,
      'padding': 4,
      'width': 160,
    };
    controller.setStyles({
      for (final id in nativeSiteCatalog.keys) id: Map.of(style),
    });
    final bytes = jsonEncode({
      'schema': 1,
      'options': {
        for (final k in [
          'hero',
          'day',
          'metrics',
          'shortcuts',
          'descriptions',
          'decoration',
          'compact',
        ])
          k: true,
        'radius': 20,
      },
      'cards': studioDefaults,
      'sections': {},
      'elementAppearance': controller.snapshot,
    });
    expect(
      utf8.encode(bytes).length,
      greaterThan(DesignContract.maxSharedBytes),
    );
    final restored = DesignContract.parse(bytes);
    expect(
      AppearanceDesign.readElements(restored['elementAppearance']).length,
      nativeSiteCatalog.length,
    );
    expect(
      () => DesignContract.parse(
        jsonEncode({
          'schema': 1,
          'cards': studioDefaults,
          'options': {},
          'extra': 'x' * DesignContract.maxSharedBytes,
        }),
      ),
      throwsFormatException,
    );
  });

  test(
    'copy and reset keep geometry isolated and preserve original behavior',
    () {
      final original = {
        'color': '#123456',
        'icon': 'book',
        'geometry': {'type': 'custom', 'width': 225, 'topEnd': 29},
      };
      final target = <String, dynamic>{'id': 'my-card', 'target': 'records'};
      final saved = AppearanceDesign.cardStyle(original);
      AppearanceDesign.applyCardStyle(target, saved);
      (target['geometry'] as Map)['width'] = 108;
      expect((original['geometry'] as Map)['width'], 225);
      expect(
        (AppearanceDesign.readOrigins({'original': saved})['original']
            as Map)['geometry']['width'],
        225,
      );
      expect(target['target'], 'records');
      expect(
        () => AppearanceDesign.readOrigins({
          'bad': {
            ...saved,
            'geometry': {'type': 'bogus'},
          },
        }),
        throwsFormatException,
      );
      const id = 'native/records/text/example';
      final controller = NativeElementController({}, onChanged: (_) {});
      addTearDown(controller.dispose);
      controller.setStyle(id, {
        'labelText': 'التلاميذ',
        'hidden': true,
        'order': 2,
      });
      controller.copyVisual({
        'geometry': {'type': 'circle'},
        'background': '#AABBCC',
      });
      controller.applyVisualTo([id], reset: false);
      expect(controller.style(id).containsKey('geometry'), false);
      controller.applyVisualTo([id], reset: true);
      expect(controller.style(id), {
        'labelText': 'التلاميذ',
        'hidden': true,
        'order': 2,
      });
    },
  );

  testWidgets('home honors card size, circle and original tap', (t) async {
    var taps = 0;
    final card = MosaicEntry(
      title: 'عنوان',
      description: 'وصف',
      icon: Icons.book,
      color: Colors.blue,
      geometry: const {'type': 'circle', 'width': 220},
      onTap: () => taps++,
    );
    await t.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: MosaicHome(
            school: 'مدرسة',
            hideHero: true,
            entries: [card],
            day: const SizedBox.shrink(),
            accent: Colors.blue,
            compact: false,
            rounded: 12,
            showDescriptions: true,
            showDay: false,
            showShortcuts: false,
            showDecoration: false,
            quickAttendance: () {},
            quickBell: () {},
            quickSettings: () {},
          ),
        ),
      ),
    );
    final circle = find.byWidgetPredicate(
      (w) => w is Material && w.shape is CircleBorder,
    );
    expect(t.getSize(circle), const Size(220, 220));
    await t.tap(circle);
    expect(taps, 1);
  });
}

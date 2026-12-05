import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';

import 'migration_fixture.dart';

void main() {
  final binding = IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  const channel = MethodChannel('madrasati/module_migration');
  testWidgets(
    'Android migrates a standalone copy and rolls back a failing plan',
    (_) async {
      final source = Uint8List.fromList(gzip.decode(base64Decode(fixtureGzip)));
      const rename = {
        'op': 'renameColumn',
        'table': 'pupils',
        'from': 'name',
        'to': 'full_name',
      };
      Future<Uint8List?> migrate(List<Map<String, String>> steps) =>
          channel.invokeMethod<Uint8List>('migrateCopy', {
            'database': source,
            'plan': {'from': 3, 'to': 4, 'steps': steps},
          });
      await expectLater(
        migrate([rename, rename]),
        throwsA(isA<PlatformException>()),
      );
      final original = await channel.invokeMapMethod<String, dynamic>(
        'inspectCopy',
        {'database': source},
      );
      expect(original!['version'], 3);
      final migrated = await migrate([
        rename,
        {
          'op': 'addColumn',
          'table': 'pupils',
          'column': 'school_year',
          'type': 'INTEGER',
        },
        {
          'op': 'createRelatedTable',
          'table': 'awards',
          'parent': 'pupils',
          'parentColumn': 'id',
        },
      ]);
      expect(migrated, isNotNull);
      final updated = await channel.invokeMapMethod<String, dynamic>(
        'inspectCopy',
        {'database': migrated},
      );
      expect(updated!['version'], 4);
      expect(updated['tables'], hasLength(4));
      expect(source, gzip.decode(base64Decode(fixtureGzip)));
      binding.reportData = {'migrated': base64Encode(migrated!)};
    },
  );
}

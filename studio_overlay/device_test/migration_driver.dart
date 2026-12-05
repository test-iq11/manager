import 'dart:convert';
import 'dart:io';

import 'package:integration_test/integration_test_driver.dart';

Future<void> main() => integrationDriver(
  responseDataCallback: (data) async {
    final encoded = data?['migrated'];
    if (encoded is! String)
      throw StateError('Android did not return the migrated database');
    await File('build/migration-device/migrated.sqlite')
        .writeAsBytes(base64Decode(encoded), flush: true);
  },
);

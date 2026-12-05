#!/usr/bin/env bash
set -euo pipefail
cd "${ADMIN_PROJECT:?}"
device=$(adb get-serialno)
# The smoke test already verified the shipping APK on this disposable emulator.
# Clear that install so a production signing key is never needed for the test driver.
adb -s "$device" uninstall iq.madrasati.madrasati_admin
flutter drive --no-pub -d "$device" --driver=test_driver/migration_driver.dart --target=integration_test/migration_test.dart
python3 tools/database_fixture.py verify .

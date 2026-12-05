#!/usr/bin/env bash
set -euo pipefail

: "${ADMIN_APK_DIST:?Set the directory containing the built APK}"
package=iq.madrasati.madrasati_admin
output=build/admin-device-smoke
mkdir -p "$output"
shopt -s nullglob
apks=("$ADMIN_APK_DIST"/*.apk)
if (( ${#apks[@]} != 1 )); then
  echo "Expected exactly one Administrative APK in $ADMIN_APK_DIST" >&2
  exit 1
fi

capture_diagnostics() {
  adb logcat -d -b crash > "$output/crash.log" || true
  adb exec-out screencap -p > "$output/last-screen.png" || true
}
trap capture_diagnostics EXIT

wait_for_text() {
  local expected="$1" screen="$2"
  for ((attempt = 0; attempt < 12; attempt++)); do
    if adb shell uiautomator dump /sdcard/admin-smoke.xml >/dev/null &&
      adb pull /sdcard/admin-smoke.xml "$output/$screen.xml" >/dev/null &&
      python3 - "$output/$screen.xml" "$package" "$expected" <<'PY'
import sys
import xml.etree.ElementTree as ET
path, package, expected = sys.argv[1:]
nodes = ET.parse(path).iter("node")
sys.exit(not any(
    node.get("package") == package
    and any(expected in node.get(attribute, "").splitlines()
            for attribute in ("text", "content-desc"))
    for node in nodes
))
PY
    then
      adb exec-out screencap -p > "$output/$screen.png"
      return 0
    fi
    sleep 1
  done
  echo "Android screen did not expose expected text: $expected" >&2
  return 1
}

adb install "${apks[0]}"
adb shell svc wifi disable
adb shell svc data disable
adb shell am start -W -n "$package/.MainActivity"
wait_for_text 'إدارة مدرستي' home
read -r tab_x tab_y < <(python3 - "$output/home.xml" "$package" <<'PY'
import re
import sys
import xml.etree.ElementTree as ET
path, package = sys.argv[1:]
for node in ET.parse(path).iter("node"):
    label = node.get("text") or node.get("content-desc") or ""
    if (node.get("package") == package and node.get("clickable") == "true"
            and label.splitlines()[0:1] == ["الأقسام"]):
        bounds = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", node.get("bounds", ""))
        if bounds:
            left, top, right, bottom = map(int, bounds.groups())
            print((left + right) // 2, (top + bottom) // 2)
            break
else:
    sys.exit("Could not locate the Sections navigation item")
PY
)
adb shell input tap "$tab_x" "$tab_y"
wait_for_text 'مكتبة الأقسام' sections
# The active tab is a persisted manager preference. Check it through the UI
# after replacing this install with the exact APK that will be delivered.
adb shell input keyevent KEYCODE_HOME
adb shell am force-stop "$package"
adb install -r "${apks[0]}"
adb shell am start -W -n "$package/.MainActivity"
wait_for_text 'مكتبة الأقسام' sections-after-reinstall

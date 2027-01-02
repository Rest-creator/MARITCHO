#!/usr/bin/env bash
# Builds the files people get: an .aab for Google Play and an .apk for the website, then checks both.
#   tool/build_release.sh
# Raise `version:` in pubspec.yaml first. Google Play refuses a number (after the +) it has seen.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
api=${API_BASE_URL:-https://maricho.restk.tech/api}
export MARITCHO_KEY_PROPERTIES=${MARITCHO_KEY_PROPERTIES:-$HOME/keystores/maritcho-upload.properties}
[ -f "$MARITCHO_KEY_PROPERTIES" ] || { echo "No upload key at $MARITCHO_KEY_PROPERTIES" >&2; exit 1; }

flutter pub get --enforce-lockfile
flutter build apk --release --dart-define=API_BASE_URL="$api"
flutter build appbundle --release --dart-define=API_BASE_URL="$api"

apk=build/app/outputs/flutter-apk/app-release.apk
aab=build/app/outputs/bundle/release/app-release.aab
tool/check_release.sh "$apk" --api "$api" --name Maritcho
tool/check_release.sh "$aab" --api "$api"
sha256sum "$apk" "$aab"

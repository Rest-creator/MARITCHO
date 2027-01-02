#!/usr/bin/env bash
# Run on every finished .apk or .aab, before anyone gets it.
#   check_release.sh FILE --api https://the.live.address/api [--name "Name under the icon"]
# Apps went out that installed, opened, and could not work: no internet permission, built for a
# development computer, signed with the debug key, or still named after the template.
set -euo pipefail
file=${1:?usage: check_release.sh FILE --api URL [--name NAME]}; shift
api='' name=''
while [ $# -gt 0 ]; do
  case $1 in
  --api) api=${2:?}; shift 2 ;;
  --name) name=${2:?}; shift 2 ;;
  *) echo "unknown option $1" >&2; exit 2 ;;
  esac
done
[ -n "$api" ] || { echo "--api is needed: the address that must be inside the app" >&2; exit 2; }
[ -s "$file" ] || { echo "$file is missing or empty" >&2; exit 2; }
sdk=${ANDROID_HOME:-$HOME/Android/Sdk}
aapt=$(find "$sdk/build-tools" -name aapt -type f 2>/dev/null | sort -V | tail -n 1)
[ -n "$aapt" ] || { echo "NOT CHECKED: no aapt under $sdk/build-tools. Set ANDROID_HOME." >&2; exit 2; }

bad=0
fail() { echo "REFUSED: $1" >&2; bad=1; }
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT

case $file in
*.aab)
  unzip -qq "$file" 'base/lib/*' base/manifest/AndroidManifest.xml -d "$tmp"
  libs=$tmp/base/lib
  permissions=$(grep -ao 'android.permission.INTERNET' "$tmp/base/manifest/AndroidManifest.xml" || true)
  signer=$("${JAVA_HOME:+$JAVA_HOME/bin/}keytool" -printcert -jarfile "$file")
  echo "NOT CHECKED in an .aab: name, version, debug switch. Look at them in the store's own page."
  ;;
*.apk)
  unzip -qq "$file" 'lib/*' -d "$tmp"
  libs=$tmp/lib
  permissions=$("$aapt" dump permissions "$file")
  signer=$("$(dirname "$aapt")/apksigner" verify --print-certs "$file" 2>&1 || true)
  about=$("$aapt" dump badging "$file")
  label=$(sed -n "s/^application-label:'\(.*\)'/\1/p" <<<"$about")
  echo "name '$label', $(grep -o "versionCode='[^']*' versionName='[^']*'" <<<"$about"), $(grep -o "targetSdkVersion:'[^']*'" <<<"$about")"
  ! grep -q '^application-debuggable' <<<"$about" || fail "this is a debug build"
  [ -z "$name" ] || [ "$label" = "$name" ] || fail "the name under the icon is '$label', not '$name'"
  ;;
*) echo "not an .apk or .aab: $file" >&2; exit 2 ;;
esac

grep -q "android.permission.INTERNET" <<<"$permissions" || fail "no internet permission: the app can never reach the server"
grep -q "CN=" <<<"$signer" || fail "not signed"
! grep -q "CN=Android Debug" <<<"$signer" || fail "signed with the debug key"

seen=0
for lib in "$libs"/*/libapp.so; do
  [ -f "$lib" ] || continue
  seen=$((seen + 1)); abi=$(basename "$(dirname "$lib")")
  grep -aqF "$api" "$lib" || fail "$abi: $api is not in the app"
  # With a scheme in front: the bare word localhost can be there for a good reason.
  dev=$(grep -aoE 'https?://(localhost|127\.0\.0\.1|10\.0\.2\.2|192\.168\.[0-9]+\.[0-9]+)(:[0-9]+)?' "$lib" | sort -u | tr '\n' ' ' || true)
  [ -z "$dev" ] || fail "$abi: development address inside: $dev"
done
[ "$seen" -gt 0 ] || fail "no Flutter code (libapp.so) found, so the addresses were not checked. A debug build?"
[ "$bad" = 0 ] || exit 1
echo "OK, $seen processor types looked at: $file"
echo "Now install this same file on a phone, sign in, and do the main thing the app is for."

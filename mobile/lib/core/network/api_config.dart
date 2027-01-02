import 'package:flutter/foundation.dart';

/// Where the app's API lives: the BFF (`/api` on the Next.js server,
/// ADR-009), not FastAPI directly. `10.0.2.2` is the Android emulator's
/// name for the host machine; override at build time with
/// `--dart-define=API_BASE_URL=https://<site>/api`.
class ApiConfig {
  static const String baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    // Only a development build may guess. The release build refuses to start
    // without an address (android/app/build.gradle.kts).
    defaultValue: kReleaseMode ? '' : 'http://10.0.2.2:3000/api',
  );

  /// A page of the website, which is on the same site as the API.
  static Uri webPage(String path) => Uri.parse(baseUrl).resolve(path);
}

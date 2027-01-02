import 'package:shared_preferences/shared_preferences.dart';

/// Wraps SharedPreferences for the stored bearer token and whose it is, so
/// the preference key names live in exactly one place.
class TokenStorage {
  static const String _tokenKey = 'auth_token';
  static const String _personIdKey = 'auth_person_id';
  static const String _roleKey = 'auth_role';

  Future<void> saveToken(String token) => _save(_tokenKey, token);

  Future<String?> getToken() => _read(_tokenKey);

  Future<void> savePerson({required String id, required String role}) async {
    await _save(_personIdKey, id);
    await _save(_roleKey, role);
  }

  Future<String?> getPersonId() => _read(_personIdKey);

  Future<void> saveRole(String role) => _save(_roleKey, role);

  Future<String?> getRole() => _read(_roleKey);

  /// The session ended, but we still know whose it was.
  Future<void> clearToken() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_tokenKey);
  }

  Future<void> clear() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_tokenKey);
    await prefs.remove(_personIdKey);
    await prefs.remove(_roleKey);
  }

  Future<void> _save(String key, String value) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(key, value);
  }

  Future<String?> _read(String key) async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(key);
  }
}

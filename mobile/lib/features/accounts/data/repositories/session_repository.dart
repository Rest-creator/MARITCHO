import 'dart:io';

import 'package:mobile/core/storage/database_helper.dart';
import 'package:mobile/core/storage/token_storage.dart';
import 'package:mobile/features/accounts/data/models/person.dart';

/// Who is signed in on this phone, and everything the phone keeps for them.
class SessionRepository {
  final TokenStorage _tokens;
  final DatabaseHelper _database;
  final Future<Directory> Function() _photoDirectory;

  SessionRepository(
    this._tokens,
    this._database, {
    required this._photoDirectory,
  });

  /// The side to open the app on, or null when nobody is signed in. Needs no
  /// connection.
  Future<String?> savedRole() async {
    if (await _tokens.getToken() == null) return null;
    return await _tokens.getRole() ?? 'BUYER';
  }

  /// Call before the first request of a new session. Another person's saved
  /// lists and unsent work must never mix with this one's.
  Future<void> startFor(Person person) async {
    final String? lastPersonId = await _tokens.getPersonId();
    if (lastPersonId != null && lastPersonId != person.id) {
      await _clearSavedData();
    }
    await _tokens.savePerson(id: person.id, role: person.role);
  }

  Future<void> rememberRole(String role) => _tokens.saveRole(role);

  /// Work done offline that Maritcho doesn't have yet.
  Future<int> unsentCount() => _database.countUnsent();

  /// Works without a connection: the phone is cleared, nothing else is needed.
  Future<void> signOut() async {
    await _tokens.clear();
    await _clearSavedData();
  }

  Future<void> _clearSavedData() async {
    await _database.clear();
    try {
      final Directory photos = await _photoDirectory();
      if (photos.existsSync()) await photos.delete(recursive: true);
    } on Exception {
      // No photo folder on this platform, or already gone.
    }
  }
}

import 'dart:math' as math;

import '../data/models/suburb.dart';

/// The 6-suburb Bulawayo pilot set, kept as an offline fallback so the
/// picker works even before the nationwide `/suburbs` list has loaded (or
/// while offline) — mirrors `frontend/src/core/format/suburbs.ts`.
const List<Suburb> defaultSuburbCoords = [
  Suburb(name: 'Entumbane', latitude: -20.22, longitude: 28.55),
  Suburb(name: 'Hillside', latitude: -20.185, longitude: 28.63),
  Suburb(name: 'Kumalo', latitude: -20.175, longitude: 28.645),
  Suburb(name: 'Luveve', latitude: -20.155, longitude: 28.53),
  Suburb(name: 'Njube', latitude: -20.197, longitude: 28.542),
  Suburb(name: 'Nkulumane', latitude: -20.205, longitude: 28.53),
];

/// Combines backend suburbs with the pilot set so the picker works
/// immediately even before the network finishes or while offline. Backend
/// entries win on a name collision (fresher/more precise data).
List<Suburb> mergeSuburbCoords(List<Suburb> serverSuburbs) {
  final byName = <String, Suburb>{
    for (final item in defaultSuburbCoords) item.name.toLowerCase(): item,
  };
  for (final item in serverSuburbs) {
    final trimmed = item.name.trim();
    if (trimmed.isEmpty) continue;
    byName[trimmed.toLowerCase()] = Suburb(
      name: trimmed,
      latitude: item.latitude,
      longitude: item.longitude,
      city: item.city,
      province: item.province,
    );
  }
  final merged = byName.values.toList()
    ..sort((a, b) => a.name.compareTo(b.name));
  return merged;
}

/// Great-circle distance in kilometres between two WGS84 coordinates.
double haversineKm(double lat1, double lon1, double lat2, double lon2) {
  double toRad(double deg) => deg * math.pi / 180;
  const r = 6371.0;
  final dLat = toRad(lat2 - lat1);
  final dLon = toRad(lon2 - lon1);
  final a =
      math.pow(math.sin(dLat / 2), 2) +
      math.cos(toRad(lat1)) *
          math.cos(toRad(lat2)) *
          math.pow(math.sin(dLon / 2), 2);
  return 2 * r * math.asin(math.min(1.0, math.sqrt(a.toDouble())));
}

class NearestSuburb {
  final String suburb;
  final double distanceKm;

  const NearestSuburb({required this.suburb, required this.distanceKm});
}

/// Finds the closest suburb centroid to a device GPS reading.
NearestSuburb findNearestSuburb(
  double latitude,
  double longitude,
  List<Suburb> serverSuburbs,
) {
  final candidates = mergeSuburbCoords(serverSuburbs);
  var bestSuburb = candidates.isNotEmpty ? candidates.first.name : 'Hillside';
  var bestKm = double.infinity;

  for (final item in candidates) {
    final km = haversineKm(latitude, longitude, item.latitude, item.longitude);
    if (km < bestKm) {
      bestKm = km;
      bestSuburb = item.name;
    }
  }

  return NearestSuburb(
    suburb: bestSuburb,
    distanceKm: bestKm.isFinite ? (bestKm * 10).round() / 10 : 0,
  );
}

/// Standard Levenshtein edit distance, for close-match typo tolerance
/// ("Khumalo" -> "Kumalo").
int _editDistance(String a, String b) {
  if (a == b) return 0;
  if (a.isEmpty) return b.length;
  if (b.isEmpty) return a.length;

  var prev = List<int>.generate(b.length + 1, (i) => i);
  var curr = List<int>.filled(b.length + 1, 0);

  for (var i = 1; i <= a.length; i += 1) {
    curr[0] = i;
    for (var j = 1; j <= b.length; j += 1) {
      final cost = a[i - 1] == b[j - 1] ? 0 : 1;
      curr[j] = [
        curr[j - 1] + 1,
        prev[j] + 1,
        prev[j - 1] + cost,
      ].reduce(math.min);
    }
    final next = prev;
    prev = curr;
    curr = next;
  }
  return prev[b.length];
}

/// True when every character of `needle` appears in order inside `haystack`.
bool _isSubsequence(String needle, String haystack) {
  var index = 0;
  for (var i = 0; i < haystack.length && index < needle.length; i += 1) {
    if (haystack[i] == needle[index]) index += 1;
  }
  return index == needle.length;
}

/// Scores how closely a suburb matches what the user is typing (0 = no
/// match). Higher scores should appear first in the suggestions list.
int suburbMatchScore(String query, String suburb) {
  final q = query.trim().toLowerCase();
  final s = suburb.trim().toLowerCase();
  if (q.isEmpty || s.isEmpty) return 0;
  if (s == q) return 100;
  if (s.startsWith(q)) return 85 + (q.length / s.length * 10).round();

  final words = s.split(RegExp(r'\s+'));
  if (words.any((word) => word.startsWith(q))) return 75;
  if (q.length >= 2 && s.contains(q)) return 65;

  if (q.length >= 2) {
    final prefixTarget = s.substring(0, math.min(s.length, q.length + 1));
    final prefixDist = _editDistance(q, prefixTarget);
    final fullDist = _editDistance(q, s);
    final minDist = math.min(prefixDist, fullDist);
    final maxAllowed = q.length >= 4 ? 2 : 1;
    if (minDist <= maxAllowed) {
      return 55 - minDist * 10;
    }
    if (_isSubsequence(q, s)) {
      return 25;
    }
  }
  return 0;
}

/// Returns suburb names ranked by closeness to `query`. When `query` is
/// empty, returns the full list so it also works as a standard picker.
List<String> matchSuburbs(String query, List<String> availableSuburbs) {
  final trimmed = query.trim();
  if (trimmed.isEmpty) return List<String>.from(availableSuburbs);

  final scored =
      availableSuburbs
          .map(
            (suburb) =>
                (suburb: suburb, score: suburbMatchScore(trimmed, suburb)),
          )
          .where((entry) => entry.score > 0)
          .toList()
        ..sort((a, b) {
          final byScore = b.score.compareTo(a.score);
          return byScore != 0 ? byScore : a.suburb.compareTo(b.suburb);
        });
  return scored.map((entry) => entry.suburb).toList();
}

/// Top close-match suburb prediction for autofill while typing.
String? predictSuburb(String query, List<String> availableSuburbs) {
  if (query.trim().isEmpty) return null;
  final matches = matchSuburbs(query, availableSuburbs);
  return matches.isNotEmpty ? matches.first : null;
}

class ResolvedSuburb {
  final String suburb;
  final String address;
  final bool isKnownSuburb;

  const ResolvedSuburb({
    required this.suburb,
    required this.address,
    required this.isKnownSuburb,
  });
}

/// Resolves a picked or written-in suburb for `POST /jobs/request`:
/// - Known suburbs (case-insensitive) use their canonical name.
/// - Custom write-in suburbs that closely resemble a known one (typo/
///   prefix/subsequence match) fall back to that closest known suburb for
///   the backend FK constraint, preserving the written-in text in `address`.
/// - Anything that doesn't resemble *any* known suburb comes back with
///   `isKnownSuburb: false` instead of being silently substituted — see
///   the equivalent web fix,
///   `Frontend_and_UI/MARITCHO-2026-12-01-unresolved-suburb-write-ins-silently-saved-as-fixed-suburb.md`,
///   for why this must never fall back to an arbitrary fixed suburb.
ResolvedSuburb resolveSuburbForJob(
  String typedSuburb,
  String address,
  List<String> availableSuburbs,
) {
  final cleanSuburb = typedSuburb.trim();
  final cleanAddress = address.trim();
  final exactMatches = availableSuburbs.where(
    (item) => item.toLowerCase() == cleanSuburb.toLowerCase(),
  );
  if (exactMatches.isNotEmpty) {
    return ResolvedSuburb(
      suburb: exactMatches.first,
      address: cleanAddress,
      isKnownSuburb: true,
    );
  }
  final prediction = predictSuburb(cleanSuburb, availableSuburbs);
  if (prediction == null) {
    return ResolvedSuburb(
      suburb: cleanSuburb,
      address: cleanAddress,
      isKnownSuburb: false,
    );
  }
  final combinedAddress =
      cleanSuburb.isNotEmpty &&
          !cleanAddress.toLowerCase().contains(cleanSuburb.toLowerCase())
      ? '$cleanAddress, $cleanSuburb'
      : cleanAddress;
  return ResolvedSuburb(
    suburb: prediction,
    address: combinedAddress,
    isKnownSuburb: true,
  );
}

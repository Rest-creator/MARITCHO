import 'package:flutter_test/flutter_test.dart';
import 'package:mobile/features/suburbs/domain/suburb_matching.dart';

const _pilotNames = [
  'Entumbane',
  'Hillside',
  'Kumalo',
  'Luveve',
  'Njube',
  'Nkulumane',
];

void main() {
  group('suburb matching & autofill prediction', () {
    test('returns all suburbs when query is empty', () {
      expect(matchSuburbs('', _pilotNames), _pilotNames);
      expect(predictSuburb('', _pilotNames), isNull);
    });

    test('narrows close matches as the user types until the right match', () {
      expect(matchSuburbs('N', _pilotNames), ['Njube', 'Nkulumane']);
      expect(matchSuburbs('Nk', _pilotNames), ['Nkulumane']);
      expect(predictSuburb('Hil', _pilotNames), 'Hillside');
      expect(predictSuburb('ent', _pilotNames), 'Entumbane');
    });

    test('tolerates small typos via edit distance', () {
      expect(predictSuburb('Hilsyde', _pilotNames), 'Hillside');
      expect(predictSuburb('Nkulumne', _pilotNames), 'Nkulumane');
    });

    test('resolves known and custom write-in suburbs for job requests', () {
      final known = resolveSuburbForJob(
        'hillside',
        '14 Harrow Rd',
        _pilotNames,
      );
      expect(known.suburb, 'Hillside');
      expect(known.address, '14 Harrow Rd');
      expect(known.isKnownSuburb, isTrue);

      final typo = resolveSuburbForJob('Hilsyde', '14 Harrow Rd', _pilotNames);
      expect(typo.isKnownSuburb, isTrue);
      expect(typo.suburb, 'Hillside');
      expect(typo.address, '14 Harrow Rd, Hilsyde');
    });

    test("flags a suburb that doesn't resemble any known suburb instead of silently substituting one", () {
      // "Burnside" is a real suburb, just not one of the 6-suburb pilot
      // set passed here — nothing in that small list resembles it.
      final unresolved = resolveSuburbForJob(
        'Burnside',
        '14 Harrow Rd',
        _pilotNames,
      );
      expect(unresolved.isKnownSuburb, isFalse);
      expect(unresolved.suburb, 'Burnside');
      // Regression guard: must never silently fall back to a fixed suburb.
      expect(unresolved.suburb, isNot('Entumbane'));
    });

    test('finds the nearest suburb from GPS coordinates', () {
      final nearHillside = findNearestSuburb(-20.184, 28.629, const []);
      expect(nearHillside.suburb, 'Hillside');
      expect(nearHillside.distanceKm, lessThan(1));

      final nearNkulumane = findNearestSuburb(-20.206, 28.531, const []);
      expect(nearNkulumane.suburb, 'Nkulumane');
    });
  });
}

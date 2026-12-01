import 'package:flutter/material.dart';
import 'package:geolocator/geolocator.dart';

import '../../../../core/theme/app_theme.dart';
import '../../data/models/suburb.dart';
import '../../domain/suburb_matching.dart';
import 'location_map.dart';

/// The result of picking a location: a known suburb name, and an optional
/// confirmed GPS pin (set via "Use my location" or tapping the map).
class PickedLocation {
  final String suburb;
  final double? latitude;
  final double? longitude;

  const PickedLocation({required this.suburb, this.latitude, this.longitude});
}

/// inDrive-style "where is this?" picker: type a suburb and see suggestions
/// below, tap one to preview it on the map, or tap "Use my location"/the map
/// itself to drop a confirmed pin. Mirrors
/// `frontend/src/features/jobs/LocationSheet.tsx` + `LocationMap.tsx`
/// (ADR-013) — web also supports dragging the pin after it's placed; this
/// version doesn't (tap again to move it instead), a deliberate smaller
/// scope tracked in `FEATURES.md`.
class LocationPicker extends StatefulWidget {
  final List<Suburb> suburbs;
  final String? initialSuburb;
  final void Function(PickedLocation location) onChanged;

  const LocationPicker({
    super.key,
    required this.suburbs,
    required this.onChanged,
    this.initialSuburb,
  });

  @override
  State<LocationPicker> createState() => _LocationPickerState();
}

class _LocationPickerState extends State<LocationPicker> {
  late final TextEditingController _searchController;
  final _focusNode = FocusNode();
  String _suburb = '';
  double? _latitude;
  double? _longitude;
  bool _isLocating = false;
  String? _statusMessage;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _suburb = widget.initialSuburb ?? '';
    _searchController = TextEditingController(text: _suburb);
    _focusNode.addListener(() => setState(() {}));
  }

  @override
  void dispose() {
    _searchController.dispose();
    _focusNode.dispose();
    super.dispose();
  }

  List<String> get _suburbNames =>
      mergeSuburbCoords(widget.suburbs).map((s) => s.name).toList();

  Suburb? get _previewSuburb {
    final exact = mergeSuburbCoords(widget.suburbs)
        .where((s) => s.name.toLowerCase() == _suburb.trim().toLowerCase());
    return exact.isNotEmpty ? exact.first : null;
  }

  void _emitChange() {
    widget.onChanged(
      PickedLocation(
        suburb: _suburb,
        latitude: _latitude,
        longitude: _longitude,
      ),
    );
  }

  void _selectSuburb(String name) {
    setState(() {
      _suburb = name;
      _searchController.text = name;
      _errorMessage = null;
    });
    _focusNode.unfocus();
    _emitChange();
  }

  Future<void> _useMyLocation() async {
    setState(() {
      _isLocating = true;
      _errorMessage = null;
      _statusMessage = null;
    });
    try {
      if (!await Geolocator.isLocationServiceEnabled()) {
        setState(() {
          _errorMessage =
              'Turn on location services, or type or pick your suburb instead.';
        });
        return;
      }
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
      }
      if (permission == LocationPermission.denied ||
          permission == LocationPermission.deniedForever) {
        setState(() {
          _errorMessage =
              'Location permission denied. Type or pick your suburb instead.';
        });
        return;
      }
      final position = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(
          accuracy: LocationAccuracy.high,
        ),
      );
      _applyPick(
        position.latitude,
        position.longitude,
        statusPrefix: 'GPS pin attached',
      );
    } catch (_) {
      setState(() {
        _errorMessage = 'Could not get your location. Check location permission or type your suburb.';
      });
    } finally {
      if (mounted) setState(() => _isLocating = false);
    }
  }

  void _applyPick(
    double latitude,
    double longitude, {
    required String statusPrefix,
  }) {
    final nearest = findNearestSuburb(latitude, longitude, widget.suburbs);
    setState(() {
      _suburb = nearest.suburb;
      _searchController.text = nearest.suburb;
      _latitude = latitude;
      _longitude = longitude;
      _statusMessage =
          '$statusPrefix · Nearest suburb: ${nearest.suburb} (${nearest.distanceKm} km)';
      _errorMessage = null;
    });
    _focusNode.unfocus();
    _emitChange();
  }

  @override
  Widget build(BuildContext context) {
    final query = _focusNode.hasFocus ? _suburb : '';
    final matches = matchSuburbs(query, _suburbNames);
    final showSuggestions = _focusNode.hasFocus && matches.isNotEmpty;
    final preview = _previewSuburb;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            const Text(
              'Suburb',
              style: TextStyle(
                fontSize: 13,
                color: AppTheme.textSecondary,
                fontWeight: FontWeight.w600,
              ),
            ),
            TextButton.icon(
              onPressed: _isLocating ? null : _useMyLocation,
              icon: const Icon(
                Icons.my_location,
                size: 14,
                color: AppTheme.cyanAccent,
              ),
              label: Text(
                _isLocating ? 'Finding location…' : 'Use my location',
                style: const TextStyle(
                  fontSize: 13,
                  color: AppTheme.cyanAccent,
                ),
              ),
            ),
          ],
        ),
        TextField(
          controller: _searchController,
          focusNode: _focusNode,
          style: const TextStyle(color: Colors.white, fontSize: 14),
          decoration: InputDecoration(
            hintText: widget.suburbs.isEmpty
                ? 'Loading suburbs…'
                : 'Choose or write in your suburb',
            hintStyle: const TextStyle(color: AppTheme.textMuted, fontSize: 13),
            filled: true,
            fillColor: AppTheme.colorBgRaised.withValues(alpha: 0.5),
            border: OutlineInputBorder(
              borderRadius: BorderRadius.circular(12),
              borderSide: const BorderSide(color: AppTheme.line),
            ),
            enabledBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(12),
              borderSide: const BorderSide(color: AppTheme.line),
            ),
            focusedBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(12),
              borderSide: const BorderSide(color: AppTheme.cyanAccent),
            ),
          ),
          onChanged: (value) {
            setState(() {
              _suburb = value;
              _latitude = null;
              _longitude = null;
            });
            _emitChange();
          },
        ),
        if (showSuggestions)
          Container(
            margin: const EdgeInsets.only(top: 6),
            constraints: const BoxConstraints(maxHeight: 180),
            decoration: BoxDecoration(
              color: AppTheme.colorBgRaised,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: AppTheme.line),
            ),
            child: ListView.builder(
              shrinkWrap: true,
              itemCount: matches.length,
              itemBuilder: (context, index) {
                final name = matches[index];
                return ListTile(
                  dense: true,
                  title: Text(
                    name,
                    style: const TextStyle(color: Colors.white, fontSize: 14),
                  ),
                  onTap: () => _selectSuburb(name),
                );
              },
            ),
          ),
        const SizedBox(height: 12),
        LocationMap(
          latitude: _latitude,
          longitude: _longitude,
          previewLatitude: preview?.latitude,
          previewLongitude: preview?.longitude,
          onPick: (lat, lon) => _applyPick(lat, lon, statusPrefix: 'Pin set'),
        ),
        const Padding(
          padding: EdgeInsets.only(top: 6),
          child: Text(
            'Tap the map to set the exact spot.',
            style: TextStyle(fontSize: 12, color: AppTheme.textMuted),
          ),
        ),
        if (_statusMessage != null)
          Padding(
            padding: const EdgeInsets.only(top: 6),
            child: Text(
              _statusMessage!,
              style: const TextStyle(fontSize: 12, color: Colors.greenAccent),
            ),
          ),
        if (_errorMessage != null)
          Padding(
            padding: const EdgeInsets.only(top: 6),
            child: Text(
              _errorMessage!,
              style: const TextStyle(fontSize: 12, color: Colors.redAccent),
            ),
          ),
      ],
    );
  }
}

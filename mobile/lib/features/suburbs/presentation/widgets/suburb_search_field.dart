import 'package:flutter/material.dart';
import 'package:geolocator/geolocator.dart';

import '../../../../core/theme/app_theme.dart';
import '../../data/models/suburb.dart';
import '../../domain/suburb_matching.dart';

/// A searchable suburb field: type and see close matches suggested below
/// (same client-side fuzzy matching as web's suburb combobox), tap one to
/// select it, or tap "Use my location" for a real GPS fix resolved to the
/// nearest known suburb. No map — for pickers where only the suburb itself
/// matters (e.g. a worker's service area), not an exact spot.
class SuburbSearchField extends StatefulWidget {
  final List<Suburb> suburbs;
  final String? initialValue;
  final String hintText;
  final bool enabled;
  final void Function(String suburb) onSelected;

  const SuburbSearchField({
    super.key,
    required this.suburbs,
    required this.onSelected,
    this.initialValue,
    this.hintText = 'Choose or write in your suburb',
    this.enabled = true,
  });

  @override
  State<SuburbSearchField> createState() => _SuburbSearchFieldState();
}

class _SuburbSearchFieldState extends State<SuburbSearchField> {
  late final TextEditingController _controller;
  final _focusNode = FocusNode();
  String _query = '';
  bool _isLocating = false;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _query = widget.initialValue ?? '';
    _controller = TextEditingController(text: _query);
    _focusNode.addListener(() => setState(() {}));
  }

  @override
  void dispose() {
    _controller.dispose();
    _focusNode.dispose();
    super.dispose();
  }

  List<String> get _suburbNames =>
      mergeSuburbCoords(widget.suburbs).map((s) => s.name).toList();

  void _select(String name) {
    setState(() {
      _query = name;
      _controller.text = name;
      _errorMessage = null;
    });
    _focusNode.unfocus();
    widget.onSelected(name);
  }

  Future<void> _useMyLocation() async {
    setState(() {
      _isLocating = true;
      _errorMessage = null;
    });
    try {
      if (!await Geolocator.isLocationServiceEnabled()) {
        setState(
          () => _errorMessage = 'Turn on location services to use this.',
        );
        return;
      }
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
      }
      if (permission == LocationPermission.denied ||
          permission == LocationPermission.deniedForever) {
        setState(() => _errorMessage = 'Location permission denied.');
        return;
      }
      final position = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(
          accuracy: LocationAccuracy.high,
        ),
      );
      final nearest = findNearestSuburb(
        position.latitude,
        position.longitude,
        widget.suburbs,
      );
      _select(nearest.suburb);
    } catch (_) {
      setState(() => _errorMessage = 'Could not get your location.');
    } finally {
      if (mounted) setState(() => _isLocating = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final query = _focusNode.hasFocus ? _query : '';
    final matches = matchSuburbs(query, _suburbNames);
    final showSuggestions = _focusNode.hasFocus && matches.isNotEmpty;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Align(
          alignment: Alignment.centerRight,
          child: TextButton.icon(
            onPressed: widget.enabled && !_isLocating ? _useMyLocation : null,
            icon: const Icon(
              Icons.my_location,
              size: 14,
              color: AppTheme.cyanAccent,
            ),
            label: Text(
              _isLocating ? 'Finding location…' : 'Use my location',
              style: const TextStyle(fontSize: 13, color: AppTheme.cyanAccent),
            ),
          ),
        ),
        TextField(
          controller: _controller,
          focusNode: _focusNode,
          enabled: widget.enabled,
          style: const TextStyle(color: Colors.white, fontSize: 14),
          decoration: InputDecoration(
            hintText: widget.suburbs.isEmpty
                ? 'Loading suburbs…'
                : widget.hintText,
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
            setState(() => _query = value);
            widget.onSelected(value);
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
                  onTap: () => _select(name),
                );
              },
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

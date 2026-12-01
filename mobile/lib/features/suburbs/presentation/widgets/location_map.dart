import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';

// Harare, roughly the geographic middle of Zimbabwe's populated area — a
// reasonable default view before any suburb/GPS pin is chosen. Mirrors
// `frontend/src/features/jobs/LocationMap.tsx`.
const LatLng _zimbabweDefaultCenter = LatLng(-17.8292, 31.0522);
const double _defaultZoom = 13;
const double _noPinZoom = 6;

/// The "where is this?" map: tap anywhere to set the job's exact location —
/// same free OpenStreetMap tiles everywhere, no API key or per-request
/// billing (ADR-012/ADR-013). Unlike the web version, the pin here isn't
/// draggable after being placed — tap again to move it instead.
class LocationMap extends StatefulWidget {
  /// The confirmed GPS pin — renders a marker. `null` until the person
  /// actually confirms a point, even if a suburb has been picked from the
  /// suggestions list.
  final double? latitude;
  final double? longitude;

  /// A suburb's centroid to recenter the view toward once one is picked
  /// from the suggestions list, before any exact pin is confirmed. View
  /// only: never renders a marker, since it isn't a confirmed location.
  final double? previewLatitude;
  final double? previewLongitude;

  /// Called with the tapped point so the caller can resolve it to a suburb
  /// and set it as the job's GPS pin.
  final void Function(double latitude, double longitude) onPick;

  const LocationMap({
    super.key,
    required this.latitude,
    required this.longitude,
    required this.onPick,
    this.previewLatitude,
    this.previewLongitude,
  });

  @override
  State<LocationMap> createState() => _LocationMapState();
}

class _LocationMapState extends State<LocationMap> {
  final _mapController = MapController();
  LatLng? _lastCentered;

  LatLng? get _recenterTarget {
    if (widget.latitude != null && widget.longitude != null) {
      return LatLng(widget.latitude!, widget.longitude!);
    }
    if (widget.previewLatitude != null && widget.previewLongitude != null) {
      return LatLng(widget.previewLatitude!, widget.previewLongitude!);
    }
    return null;
  }

  @override
  void didUpdateWidget(LocationMap oldWidget) {
    super.didUpdateWidget(oldWidget);
    final target = _recenterTarget;
    if (target != null && target != _lastCentered) {
      _lastCentered = target;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _mapController.move(target, _defaultZoom);
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final target = _recenterTarget;
    final hasPin = widget.latitude != null && widget.longitude != null;

    return ClipRRect(
      borderRadius: BorderRadius.circular(16),
      child: SizedBox(
        height: 220,
        child: FlutterMap(
          mapController: _mapController,
          options: MapOptions(
            initialCenter: target ?? _zimbabweDefaultCenter,
            initialZoom: target != null ? _defaultZoom : _noPinZoom,
            onTap: (tapPosition, point) =>
                widget.onPick(point.latitude, point.longitude),
          ),
          children: [
            TileLayer(
              urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
              userAgentPackageName: 'com.maritcho.mobile',
            ),
            if (hasPin)
              MarkerLayer(
                markers: [
                  Marker(
                    point: LatLng(widget.latitude!, widget.longitude!),
                    width: 36,
                    height: 36,
                    alignment: Alignment.topCenter,
                    child: const Icon(
                      Icons.location_pin,
                      size: 36,
                      color: Colors.redAccent,
                    ),
                  ),
                ],
              ),
            const SimpleAttributionWidget(
              source: Text('OpenStreetMap contributors'),
            ),
          ],
        ),
      ),
    );
  }
}

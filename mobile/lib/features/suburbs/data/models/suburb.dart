import 'package:equatable/equatable.dart';
import 'package:mobile/core/json/json_number.dart';

class Suburb extends Equatable {
  final String name;
  final double latitude;
  final double longitude;
  final String? city;
  final String? province;

  const Suburb({
    required this.name,
    required this.latitude,
    required this.longitude,
    this.city,
    this.province,
  });

  factory Suburb.fromJson(Map<String, dynamic> json) {
    return Suburb(
      name: json['name'] as String,
      latitude: readRequiredDecimal(json['latitude']),
      longitude: readRequiredDecimal(json['longitude']),
      city: json['city'] as String?,
      province: json['province'] as String?,
    );
  }

  @override
  List<Object?> get props => [name, latitude, longitude, city, province];
}

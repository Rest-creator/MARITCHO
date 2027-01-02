import 'package:equatable/equatable.dart';

/// Someone the signed-in person blocked. Clients have no public name, so
/// the job they were blocked from says who it was.
class BlockedPerson extends Equatable {
  final String personId;
  final String? name;
  final String? jobTrade;
  final String? jobSuburb;

  const BlockedPerson({
    required this.personId,
    this.name,
    this.jobTrade,
    this.jobSuburb,
  });

  factory BlockedPerson.fromJson(Map<String, dynamic> json) {
    return BlockedPerson(
      personId: json['person_id'] as String,
      name: json['name'] as String?,
      jobTrade: json['job_trade'] as String?,
      jobSuburb: json['job_suburb'] as String?,
    );
  }

  String get label {
    if (name case final String known) return known;
    if (jobTrade != null && jobSuburb != null) {
      final String trade = jobTrade!.toLowerCase().replaceAll('_', ' ');
      return 'Client, $trade job in $jobSuburb';
    }
    return 'Someone without a public name';
  }

  @override
  List<Object?> get props => [personId, name, jobTrade, jobSuburb];
}

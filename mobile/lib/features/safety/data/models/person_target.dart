import 'package:equatable/equatable.dart';

import 'package:mobile/features/safety/data/models/report_reason.dart';

/// Who a report or block is about. A client is named by their job, because
/// their own name isn't public; a worker by their id, with the job if any.
class PersonTarget extends Equatable {
  final String name;
  final String? personId;
  final String? jobId;
  final bool isClient;

  /// Hired on [jobId], so the report is about the work itself (ADR-016)
  /// and not about what they wrote or showed (ADR-019).
  final bool isHired;

  const PersonTarget.client({
    required String this.jobId,
    this.personId,
    this.isHired = false,
  }) : name = 'the client',
       isClient = true;

  const PersonTarget.worker({
    required String this.personId,
    this.jobId,
    this.name = 'this worker',
    this.isHired = false,
  }) : isClient = false;

  List<ReportReason> get reasons => switch ((isHired, isClient)) {
    (false, _) => const <ReportReason>[
      ReportReason.offensive,
      ReportReason.scam,
      ReportReason.unsafe,
      ReportReason.other,
    ],
    (true, true) => const <ReportReason>[
      ReportReason.didntPay,
      ReportReason.paidLess,
      ReportReason.notThere,
      ReportReason.unsafe,
      ReportReason.other,
    ],
    (true, false) => const <ReportReason>[
      ReportReason.didntCome,
      ReportReason.tookMoney,
      ReportReason.changedPrice,
      ReportReason.unsafe,
      ReportReason.other,
    ],
  };

  @override
  List<Object?> get props => [name, personId, jobId, isClient, isHired];
}

import 'package:flutter_bloc/flutter_bloc.dart';

import 'package:mobile/core/error/failure.dart';
import 'package:mobile/core/error/result.dart';
import 'package:mobile/features/safety/data/models/blocked_person.dart';
import 'package:mobile/features/safety/data/models/person_target.dart';
import 'package:mobile/features/safety/data/models/report_reason.dart';
import 'package:mobile/features/safety/data/repositories/safety_repository.dart';
import 'package:mobile/features/safety/presentation/cubit/safety_state.dart';

/// Reports or blocks one person.
class SafetyCubit extends Cubit<SafetyState> {
  final SafetyRepository _repository;
  final PersonTarget target;

  SafetyCubit(this._repository, {required this.target})
    : super(const SafetyState());

  /// Whether to offer Block or Unblock. Without an answer it offers Block,
  /// which changes nothing for someone who is already blocked.
  Future<void> load() async {
    if (target.personId == null) return;
    final Result<List<BlockedPerson>, Failure> result = await _repository
        .listBlocked();
    if (isClosed) return;
    result.match(
      onOk: (List<BlockedPerson> people) => emit(
        state.copyWith(
          isBlocked:
              state.hasJustBlocked ||
              people.any(
                (BlockedPerson person) => person.personId == target.personId,
              ),
        ),
      ),
      onError: (_) {},
    );
  }

  Future<void> report(ReportReason reason, String details) {
    final String words = details.trim();
    return _run(
      () => _repository.report(
        target,
        reason: reason,
        details: words.isEmpty ? null : words,
      ),
      onDone: () => state.copyWith(isBusy: false, isReported: true),
    );
  }

  Future<void> block() => _run(
    () => _repository.block(target),
    onDone: () =>
        state.copyWith(isBusy: false, isBlocked: true, hasJustBlocked: true),
  );

  Future<void> unblock() async {
    final String? personId = target.personId;
    if (personId == null) return;
    await _run(
      () => _repository.unblock(personId),
      onDone: () => state.copyWith(
        isBusy: false,
        isBlocked: false,
        hasJustBlocked: false,
      ),
    );
  }

  Future<void> _run(
    Future<Result<void, Failure>> Function() action, {
    required SafetyState Function() onDone,
  }) async {
    if (state.isBusy) return;
    emit(state.copyWith(isBusy: true));
    final Result<void, Failure> result = await action();
    if (isClosed) return;
    result.match(
      onOk: (_) => emit(onDone()),
      onError: (Failure failure) =>
          emit(state.copyWith(isBusy: false, errorMessage: failure.message)),
    );
  }
}

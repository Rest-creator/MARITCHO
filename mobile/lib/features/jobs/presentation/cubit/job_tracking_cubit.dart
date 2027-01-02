import 'package:flutter_bloc/flutter_bloc.dart';

import '../../data/repositories/jobs_repository.dart';
import 'job_tracking_state.dart';

class JobTrackingCubit extends Cubit<JobTrackingState> {
  final JobsRepository _jobsRepository;

  JobTrackingCubit(this._jobsRepository) : super(JobTrackingInitial());

  /// The job a page was opened with can be old: the worker may have sent the
  /// price since.
  Future<void> refresh(String jobId) async {
    final result = await _jobsRepository.getJob(jobId);
    if (isClosed || state is JobTrackingSubmitting) return;

    // Bloc drops a state equal to the last one; a second failure must show too.
    emit(JobTrackingInitial());

    result.fold(
      onOk: (job) => emit(JobTrackingRefreshed(job)),
      onError: (_) => emit(JobTrackingRefreshFailure()),
    );
  }

  Future<void> completeJob({
    required String jobId,
    required String whatWasDone,
    String? clientWords,
  }) async {
    emit(JobTrackingSubmitting());

    final result = await _jobsRepository.completeJob(
      jobId: jobId,
      whatWasDone: whatWasDone,
      clientWords: clientWords,
    );

    result.fold(
      onOk: (job) => emit(JobTrackingSuccess(job)),
      onError: (failure) => emit(JobTrackingFailure(failure.message)),
    );
  }
}

import 'package:flutter_bloc/flutter_bloc.dart';

import 'package:mobile/core/error/failure.dart';
import 'package:mobile/core/error/result.dart';
import 'package:mobile/features/jobs/data/models/job.dart';
import 'package:mobile/features/jobs/data/repositories/jobs_repository.dart';
import 'package:mobile/features/messaging/data/models/chat_message.dart';
import 'package:mobile/features/safety/data/models/person_target.dart';
import 'package:mobile/features/workers/data/models/worker_directory_item.dart';
import 'package:mobile/features/workers/data/repositories/workers_repository.dart';

/// Who can be reported or blocked from a chat: the client, or for the client
/// every worker who wrote, as several can while the job is open.
class ChatPeopleCubit extends Cubit<List<PersonTarget>> {
  final JobsRepository jobsRepository;
  final WorkersRepository workersRepository;
  final String jobId;

  ChatPeopleCubit({
    required this.jobsRepository,
    required this.workersRepository,
    required this.jobId,
  }) : super(const <PersonTarget>[]);

  Future<void> load(List<ChatMessage> messages, String? currentUserId) async {
    final Result<Job, Failure> result = await jobsRepository.getJob(jobId);
    if (isClosed || result.isError || currentUserId == null) return;
    final Job job = result.okValue;
    if (currentUserId != job.buyerId) {
      emit(<PersonTarget>[
        PersonTarget.client(jobId: jobId, personId: job.buyerId),
      ]);
      return;
    }
    final Set<String> workerIds = <String>{
      ?job.workerId,
      for (final ChatMessage message in messages) message.senderId,
    }..remove(currentUserId);
    final List<PersonTarget> people = await Future.wait(workerIds.map(_worker));
    if (!isClosed) emit(people);
  }

  Future<PersonTarget> _worker(String workerId) async {
    final Result<WorkerPublicProfile, Failure> profile = await workersRepository
        .getWorkerProfile(workerId);
    return profile.fold(
      onOk: (WorkerPublicProfile worker) => PersonTarget.worker(
        personId: workerId,
        jobId: jobId,
        name: worker.name,
      ),
      onError: (_) => PersonTarget.worker(personId: workerId, jobId: jobId),
    );
  }
}

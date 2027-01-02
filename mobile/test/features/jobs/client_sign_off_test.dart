import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:mobile/core/error/failure.dart';
import 'package:mobile/core/error/result.dart';
import 'package:mobile/core/navigation/app_router.dart';
import 'package:mobile/core/storage/database_helper.dart';
import 'package:mobile/features/jobs/data/models/job.dart';
import 'package:mobile/features/jobs/data/models/match_candidate.dart';
import 'package:mobile/features/jobs/data/repositories/jobs_repository.dart';
import 'package:mobile/features/jobs/presentation/pages/employer_home_page.dart';

/// One job on a pretend server; change [status] to what the worker did.
class _Server extends JobsRepository {
  String status;
  bool isOffline = false;
  int completed = 0;

  _Server(this.status) : super(Dio(), DatabaseHelper());

  Job get _job => Job(
    id: 'job-1',
    buyerId: 'buyer-1',
    workerId: 'worker-1',
    status: status,
    trade: 'PLUMBING',
    suburb: 'Nkulumane',
    address: '12 Fife Street',
    problemDescription: 'Leaking tap',
    budgetAmount: null,
    currency: 'USD',
    quoteAmount: status == 'BOOKED' ? null : 45,
    createdAt: DateTime(2027),
  );

  @override
  Future<Result<List<Job>, Failure>> listMine() async => Ok([_job]);

  @override
  Future<Result<Job, Failure>> getJob(String jobId) async =>
      isOffline ? const Error(NetworkFailure(message: 'No signal')) : Ok(_job);

  @override
  Future<Result<List<MatchCandidate>, Failure>> getMatches(
    String jobId,
  ) async => const Ok([]);

  @override
  Future<Result<Job, Failure>> completeJob({
    required String jobId,
    required String whatWasDone,
    String? clientWords,
  }) async {
    completed++;
    status = 'COMPLETED';
    return Ok(_job);
  }

  @override
  Future<Result<void, Failure>> submitReview({
    required String jobId,
    required int rating,
    List<String> tags = const [],
    String? comment,
  }) async => const Ok(null);
}

final _signOff = find.text('Confirm Done');

Future<void> _openJobFromHome(WidgetTester tester, _Server server) async {
  tester.view.physicalSize = const Size(1080, 4000);
  tester.view.devicePixelRatio = 2;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    RepositoryProvider<JobsRepository>.value(
      value: server,
      child: const MaterialApp(
        home: Scaffold(body: EmployerHomePage()),
        onGenerateRoute: onGenerateRoute,
      ),
    ),
  );
  await tester.pumpAndSettle();
  await tester.tap(find.text('Leaking tap'));
  await tester.pumpAndSettle();
}

Future<void> _pullDown(WidgetTester tester) async {
  await tester.fling(
    find.text('Location: Nkulumane'),
    const Offset(0, 1000),
    2000,
  );
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('a client signs off a job in progress from home', (tester) async {
    final server = _Server('IN_PROGRESS');
    await _openJobFromHome(tester, server);

    expect(find.text('Price: US\$45.00'), findsOneWidget);
    await tester.enterText(find.byType(TextField).first, 'Fixed the tap');
    await tester.tap(_signOff);
    await tester.pumpAndSettle();

    expect(server.completed, 1);
    // Back home, and the list shows what just happened.
    expect(find.text('YOUR JOBS'), findsOneWidget);
    await tester.tap(find.text('Leaking tap'));
    await tester.pumpAndSettle();
    expect(find.text('You signed this job off.'), findsOneWidget);
  });

  testWidgets('sign-off appears once the worker sends the price', (
    tester,
  ) async {
    final server = _Server('BOOKED');
    await _openJobFromHome(tester, server);
    expect(_signOff, findsNothing);

    server.status = 'IN_PROGRESS';
    await _pullDown(tester);
    expect(_signOff, findsOneWidget);
  });

  testWidgets('a job from an old list opens as it is now', (tester) async {
    final server = _Server('BOOKED');
    await _openJobFromHome(tester, server);
    Navigator.of(tester.element(find.text('Location: Nkulumane'))).pop();
    await tester.pumpAndSettle();

    server.status = 'IN_PROGRESS';
    await tester.tap(find.text('Leaking tap'));
    await tester.pumpAndSettle();
    expect(_signOff, findsOneWidget);
  });

  testWidgets('without signal the job still opens', (tester) async {
    final server = _Server('IN_PROGRESS')..isOffline = true;
    await _openJobFromHome(tester, server);
    expect(_signOff, findsOneWidget);
    expect(find.textContaining("Couldn't check for changes"), findsOneWidget);

    // It says so every time, not only the first.
    await tester.pump(const Duration(seconds: 5));
    await tester.pumpAndSettle();
    expect(find.textContaining("Couldn't check for changes"), findsNothing);
    await _pullDown(tester);
    expect(find.textContaining("Couldn't check for changes"), findsOneWidget);
  });

  for (final (status, words) in [
    ('DISPUTED', 'The worker has been asked'),
    ('CANCELLED', 'Maritcho ended this job'),
  ]) {
    testWidgets('a $status job says where it stands', (tester) async {
      await _openJobFromHome(tester, _Server(status));
      expect(find.textContaining(words), findsOneWidget);
      expect(_signOff, findsNothing);
    });
  }

  for (final status in ['REQUESTED', 'MATCHED']) {
    testWidgets('a $status job still opens the applicants', (tester) async {
      await _openJobFromHome(tester, _Server(status));
      expect(find.text('Applicants'), findsOneWidget);
    });
  }
}

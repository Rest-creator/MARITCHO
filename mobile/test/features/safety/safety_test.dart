import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:mobile/core/navigation/app_router.dart';
import 'package:mobile/core/storage/database_helper.dart';
import 'package:mobile/features/jobs/data/models/open_job.dart';
import 'package:mobile/features/jobs/data/repositories/jobs_repository.dart';
import 'package:mobile/features/messaging/data/models/chat_message.dart';
import 'package:mobile/features/messaging/presentation/cubit/chat_people_cubit.dart';
import 'package:mobile/features/safety/data/models/person_target.dart';
import 'package:mobile/features/safety/data/models/report_reason.dart';
import 'package:mobile/features/safety/data/repositories/safety_repository.dart';
import 'package:mobile/features/safety/presentation/widgets/blocked_people_card.dart';
import 'package:mobile/features/safety/presentation/widgets/safety_button.dart';
import 'package:mobile/features/workers/data/repositories/workers_repository.dart';

import '../../support/fake_http_adapter.dart';

const Map<String, dynamic> _blockedClient = <String, dynamic>{
  'person_id': 'client-1',
  'name': null,
  'job_trade': 'PLUMBING',
  'job_suburb': 'Hillside',
  'created_at': '2027-01-02T08:00:00Z',
};

/// What was sent, without the reads.
List<(String, String, Object?)> _sent(FakeHttpAdapter server) => server.requests
    .where((RequestOptions request) => request.method != 'GET')
    .map(
      (RequestOptions request) => (request.method, request.path, request.data),
    )
    .toList();

Future<void> _show(
  WidgetTester tester,
  FakeHttpAdapter server,
  Widget child,
) async {
  tester.view.physicalSize = const Size(1080, 3000);
  tester.view.devicePixelRatio = 2;
  addTearDown(tester.view.reset);
  final Dio dio = fakeDio(server);
  await tester.pumpWidget(
    MultiRepositoryProvider(
      providers: [
        RepositoryProvider<SafetyRepository>.value(
          value: SafetyRepository(dio),
        ),
        RepositoryProvider<JobsRepository>.value(
          value: JobsRepository(dio, DatabaseHelper()),
        ),
      ],
      child: MaterialApp(
        home: Scaffold(body: child),
        onGenerateRoute: onGenerateRoute,
      ),
    ),
  );
  await tester.pumpAndSettle();
}

void main() {
  group('what is sent', () {
    late FakeHttpAdapter server;
    late SafetyRepository repository;

    setUp(() {
      server = FakeHttpAdapter((_) => const FakeReply(201, <String, Object>{}));
      repository = SafetyRepository(fakeDio(server));
    });

    test('a client is named by their job, never by their id', () async {
      const PersonTarget client = PersonTarget.client(
        jobId: 'job-1',
        personId: 'client-1',
      );
      await repository.report(client, reason: ReportReason.scam);
      await repository.block(client);
      expect(server.requests.map((RequestOptions r) => r.data), [
        {'reason': 'SCAM', 'job_id': 'job-1'},
        {'job_id': 'job-1'},
      ]);
    });

    test('someone hired is reported on the job itself', () async {
      const PersonTarget worker = PersonTarget.worker(
        personId: 'worker-1',
        jobId: 'job-1',
        isHired: true,
      );
      expect(worker.reasons, contains(ReportReason.didntCome));
      await repository.report(worker, reason: ReportReason.didntCome);
      expect(server.requests.single.path, '/jobs/job-1/report');
      expect(server.requests.single.data, {'reason': 'DIDNT_COME'});
    });

    test('no signal comes back as an error, not an exception', () async {
      final SafetyRepository offline = SafetyRepository(
        fakeDio(FakeHttpAdapter(noSignal)),
      );
      final result = await offline.unblock('client-1');
      expect(result.errorValue.message, contains('Check your connection'));
    });
  });

  testWidgets('report, then block, from one sheet', (tester) async {
    final FakeHttpAdapter server = FakeHttpAdapter(
      (RequestOptions request) => request.method == 'GET'
          ? const FakeReply(200, <Object>[])
          : const FakeReply(201, <String, Object>{}),
    );
    int blocked = 0;
    await _show(
      tester,
      server,
      SafetyButton(
        target: const PersonTarget.worker(personId: 'worker-1', name: 'Tendai'),
        onBlocked: () => blocked++,
      ),
    );
    await tester.tap(find.text('Report or block'));
    await tester.pumpAndSettle();

    // "Something else" needs words.
    await tester.tap(find.text('Something else'));
    await tester.pump();
    await tester.tap(find.text('Send report'));
    await tester.pump();
    expect(_sent(server), isEmpty);
    await tester.enterText(find.byType(TextField), 'Fake photos');
    await tester.pump();
    await tester.tap(find.text('Send report'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Maritcho has your report'), findsOneWidget);

    await tester.tap(find.text('Block Tendai'));
    await tester.pumpAndSettle();
    expect(find.text('Unblock Tendai'), findsOneWidget);
    Navigator.of(tester.element(find.text('Unblock Tendai'))).pop();
    await tester.pumpAndSettle();
    expect(blocked, 1);
    expect(_sent(server).map(((String, String, Object?) call) => call.$2), [
      '/reports',
      '/blocks',
    ]);
  });

  testWidgets("the server's refusal is shown in the sheet", (tester) async {
    final FakeHttpAdapter server = FakeHttpAdapter(
      (RequestOptions request) => request.method == 'GET'
          ? const FakeReply(200, <Object>[])
          : const FakeReply(409, <String, Object>{'detail': 'Already sent.'}),
    );
    await _show(
      tester,
      server,
      const SafetyButton(target: PersonTarget.client(jobId: 'job-1')),
    );
    await tester.tap(find.text('Report or block'));
    await tester.pumpAndSettle();
    await tester.tap(find.text(ReportReason.scam.label));
    await tester.pump();
    await tester.tap(find.text('Send report'));
    await tester.pumpAndSettle();
    expect(find.text('Already sent.'), findsOneWidget);
  });

  testWidgets('a worker can block the client from an open job', (tester) async {
    final FakeHttpAdapter server = FakeHttpAdapter((_) => const FakeReply(204));
    await _show(
      tester,
      server,
      Builder(
        builder: (BuildContext context) => TextButton(
          onPressed: () => Navigator.of(context).pushNamed(
            '/job-detail',
            arguments: OpenJob.fromJson(const <String, dynamic>{
              'job_id': 'job-1',
              'trade': 'PLUMBING',
              'suburb': 'Hillside',
              'budget_amount': '20',
              'problem_description': 'Leaking tap',
              'distance_band': 'SAME_SUBURB',
              'distance_km': 1.2,
            }),
          ),
          child: const Text('Open the job'),
        ),
      ),
    );
    await tester.tap(find.text('Open the job'));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Report or block'));
    await tester.tap(find.text('Report or block'));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Block the client'));
    await tester.tap(find.text('Block the client'));
    await tester.pumpAndSettle();
    Navigator.of(tester.element(find.textContaining('You blocked the client')))
        .pop();
    await tester.pumpAndSettle();
    // Back on the list: that job isn't theirs to see any more.
    expect(find.text('Open the job'), findsOneWidget);
    expect(_sent(server).single.$3, {'job_id': 'job-1'});
  });

  testWidgets('the account page lists and unblocks people', (tester) async {
    final FakeHttpAdapter server = FakeHttpAdapter(
      (RequestOptions request) => request.method == 'GET'
          ? const FakeReply(200, <Object>[_blockedClient])
          : const FakeReply(204),
    );
    await _show(tester, server, const BlockedPeopleCard());
    expect(find.text('Client, plumbing job in Hillside'), findsOneWidget);
    await tester.tap(find.text('Unblock'));
    await tester.pumpAndSettle();
    expect(find.text("You haven't blocked anyone."), findsOneWidget);
    expect(_sent(server).single.$2, '/blocks/client-1');
  });

  test('a client gets every worker in the chat, a worker the client', () async {
    final Dio dio = fakeDio(
      FakeHttpAdapter(
        (RequestOptions request) => request.path == '/jobs/job-1'
            ? const FakeReply(200, <String, Object?>{
                'id': 'job-1',
                'buyer_id': 'client-1',
                'worker_id': null,
                'status': 'MATCHED',
                'trade': 'PLUMBING',
                'suburb': 'Hillside',
                'address': '',
                'created_at': '2027-01-02T08:00:00Z',
              })
            : const FakeReply(404, <String, Object>{'detail': 'Not found'}),
      ),
    );
    ChatMessage from(String senderId) => ChatMessage(
      id: senderId,
      jobId: 'job-1',
      senderId: senderId,
      messageType: 'TEXT',
      createdAt: DateTime(2027),
    );
    final List<ChatMessage> messages = <ChatMessage>[
      from('worker-1'),
      from('client-1'),
      from('worker-2'),
      from('worker-1'),
    ];
    final ChatPeopleCubit cubit = ChatPeopleCubit(
      jobsRepository: JobsRepository(dio, DatabaseHelper()),
      workersRepository: WorkersRepository(dio, DatabaseHelper()),
      jobId: 'job-1',
    );
    addTearDown(cubit.close);
    await cubit.load(messages, 'client-1');
    expect(cubit.state.map((PersonTarget person) => person.personId), [
      'worker-1',
      'worker-2',
    ]);
    await cubit.load(messages, 'worker-1');
    expect(cubit.state.single.isClient, isTrue);
  });
}

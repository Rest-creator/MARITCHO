import 'dart:io';

import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:mobile/core/navigation/app_router.dart';
import 'package:mobile/core/network/session_expiry_interceptor.dart';
import 'package:mobile/core/storage/database_helper.dart';
import 'package:mobile/core/storage/token_storage.dart';
import 'package:mobile/features/accounts/data/repositories/account_repository.dart';
import 'package:mobile/features/accounts/data/repositories/auth_repository.dart';
import 'package:mobile/features/accounts/data/repositories/session_repository.dart';
import 'package:mobile/features/accounts/presentation/pages/delete_account_page.dart';
import 'package:mobile/features/accounts/presentation/widgets/session_card.dart';

import '../../support/fake_http_adapter.dart';

/// What the phone keeps besides the sign-in itself.
class _FakeDatabase implements DatabaseHelper {
  int unsent = 0;
  int cleared = 0;

  @override
  Future<int> countUnsent() async => unsent;

  @override
  Future<void> clear() async => cleared++;

  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

Map<String, Object?> _signInReply(String id) => <String, Object?>{
  'access_token': 'token-$id',
  'user': <String, Object?>{
    'id': id,
    'phone': '+263771000001',
    'role': 'WORKER',
  },
};

void main() {
  late TokenStorage tokens;
  late _FakeDatabase database;
  late SessionRepository session;

  setUp(() {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    tokens = TokenStorage();
    database = _FakeDatabase();
    session = SessionRepository(
      tokens,
      database,
      photoDirectory: () async => throw const FileSystemException('none'),
    );
  });

  Future<void> signIn(String id) async {
    final Dio dio = fakeDio(
      FakeHttpAdapter((_) => FakeReply(200, _signInReply(id))),
    );
    final result = await AuthRepository(
      dio,
      tokens,
      onSignedIn: session.startFor,
    ).signIn(phone: '0771000001', password: 'password1');
    expect(result.isOk, isTrue);
  }

  Widget page(Widget child, Dio dio) => MultiRepositoryProvider(
    providers: [
      RepositoryProvider<SessionRepository>.value(value: session),
      RepositoryProvider<AccountRepository>.value(
        value: AccountRepository(dio),
      ),
    ],
    child: MaterialApp(
      onGenerateRoute: (RouteSettings settings) => settings.name == '/'
          ? MaterialPageRoute<void>(builder: (_) => const Text('Welcome'))
          : onGenerateRoute(settings),
      onGenerateInitialRoutes: (_) => [
        MaterialPageRoute<void>(builder: (_) => Scaffold(body: child)),
      ],
    ),
  );

  group('staying signed in', () {
    test(
      'the app opens on the same side again, without a connection',
      () async {
        expect(await session.savedRole(), isNull);
        await signIn('p1');
        expect(await session.savedRole(), 'WORKER');
        await session.rememberRole('BUYER');
        expect(await session.savedRole(), 'BUYER');
      },
    );

    test(
      'the same person keeps their unsent work, the next one starts empty',
      () async {
        await signIn('p1');
        await tokens.clearToken();
        await signIn('p1');
        expect(database.cleared, 0);
        await signIn('p2');
        expect(database.cleared, 1);
      },
    );
  });

  group('a session the server refuses', () {
    Future<int> endedAfter(
      FakeReply Function(RequestOptions) reply, {
      String path = '/users/me',
      bool signedIn = true,
    }) async {
      int ended = 0;
      final Dio dio = fakeDio(FakeHttpAdapter(reply))
        ..interceptors.add(SessionExpiryInterceptor((_) async => ended++));
      try {
        await dio.get<void>(
          path,
          options: Options(
            headers: signedIn ? {'Authorization': 'Bearer x'} : null,
          ),
        );
      } on DioException {
        // Expected: the page still gets its error.
      }
      return ended;
    }

    test('ends on 401 only', () async {
      expect(await endedAfter((_) => const FakeReply(401)), 1);
      expect(await endedAfter((_) => const FakeReply(403)), 0);
      expect(await endedAfter((_) => const FakeReply(500)), 0);
      expect(await endedAfter(noSignal), 0);
    });

    test('a wrong password while signing in is not an ended session', () async {
      expect(
        await endedAfter((_) => const FakeReply(401), path: '/session'),
        0,
      );
      expect(await endedAfter((_) => const FakeReply(401), signedIn: false), 0);
    });
  });

  group('signing out', () {
    testWidgets('clears the phone without a connection', (tester) async {
      await tester.runAsync(() => signIn('p1'));
      await tester.pumpWidget(
        page(const SessionCard(), fakeDio(FakeHttpAdapter(noSignal))),
      );
      await tester.tap(find.text('Sign out'));
      await tester.pumpAndSettle();
      expect(find.text('Welcome'), findsOneWidget);
      expect(await tokens.getToken(), isNull);
      expect(database.cleared, 1);
    });

    testWidgets('warns first when work is not sent yet', (tester) async {
      await tester.runAsync(() => signIn('p1'));
      database.unsent = 2;
      await tester.pumpWidget(
        page(const SessionCard(), fakeDio(FakeHttpAdapter(noSignal))),
      );
      await tester.tap(find.text('Sign out'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Stay signed in'));
      await tester.pumpAndSettle();
      expect(await tokens.getToken(), 'token-p1');
      expect(database.cleared, 0);
    });
  });

  group('deleting the account', () {
    Future<void> submit(WidgetTester tester, Dio dio) async {
      tester.view.physicalSize = const Size(360, 640);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      await tester.pumpWidget(page(const DeleteAccountPage(), dio));
      final Finder button = find.widgetWithText(
        FilledButton,
        'Delete my account',
      );
      await tester.scrollUntilVisible(
        button,
        100,
        scrollable: find.byType(Scrollable).first,
      );
      expect(tester.widget<FilledButton>(button).onPressed, isNull);
      await tester.enterText(find.byType(TextField), 'password1');
      await tester.pump();
      await tester.ensureVisible(button);
      await tester.tap(button);
      // A second tap before the answer must not send it again.
      await tester.tap(button, warnIfMissed: false);
      await tester.pumpAndSettle();
    }

    testWidgets('sends the password once and clears the phone', (tester) async {
      await tester.runAsync(() => signIn('p1'));
      final FakeHttpAdapter server = FakeHttpAdapter(
        (_) => const FakeReply(204),
      );
      await submit(tester, fakeDio(server));
      expect(server.requests.single.path, '/users/me/delete');
      expect(server.requests.single.data, {'password': 'password1'});
      expect(find.text('Welcome'), findsOneWidget);
      expect(await tokens.getToken(), isNull);
      expect(database.cleared, 1);
    });

    testWidgets('a refusal says why and changes nothing', (tester) async {
      await tester.runAsync(() => signIn('p1'));
      await submit(
        tester,
        fakeDio(
          FakeHttpAdapter(
            (_) => const FakeReply(409, {
              'detail': 'You have a job that is open.',
            }),
          ),
        ),
      );
      expect(find.text('You have a job that is open.'), findsOneWidget);
      expect(await tokens.getToken(), 'token-p1');
      expect(database.cleared, 0);
    });
  });
}

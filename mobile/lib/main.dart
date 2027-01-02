import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:path_provider/path_provider.dart';
import 'package:sqflite_common_ffi/sqflite_common_ffi.dart';

import 'core/navigation/app_router.dart';
import 'core/network/api_client.dart';
import 'core/storage/database_helper.dart';
import 'core/storage/token_storage.dart';
import 'core/sync/sqlite_outbox.dart';
import 'core/sync/sync_scheduler.dart';
import 'core/sync/sync_service.dart';
import 'core/theme/app_theme.dart';
import 'features/accounts/data/repositories/account_repository.dart';
import 'features/accounts/data/repositories/auth_repository.dart';
import 'features/accounts/data/repositories/session_repository.dart';
import 'features/jobs/data/repositories/job_work_repository.dart';
import 'features/jobs/data/repositories/jobs_repository.dart';
import 'features/messaging/data/repositories/chat_repository.dart';
import 'features/safety/data/repositories/safety_repository.dart';
import 'features/suburbs/data/repositories/suburbs_repository.dart';
import 'features/workers/data/repositories/work_screen_repository.dart';
import 'features/workers/data/repositories/workers_repository.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // On desktop platforms (Linux, macOS, Windows), initialize FFI databaseFactory
  if (!kIsWeb && (Platform.isLinux || Platform.isMacOS || Platform.isWindows)) {
    sqfliteFfiInit();
    databaseFactory = databaseFactoryFfi;
  }

  final tokenStorage = TokenStorage();
  final dbHelper = DatabaseHelper();
  Future<Directory> photoDirectory() async => Directory(
    '${(await getApplicationDocumentsDirectory()).path}/outbox_photos',
  );
  final sessionRepository = SessionRepository(
    tokenStorage,
    dbHelper,
    photoDirectory: photoDirectory,
  );
  final navigatorKey = GlobalKey<NavigatorState>();
  final dio = buildApiDio(
    tokenStorage,
    onSessionExpired: (String authorization) async {
      // Several requests can fail together, and one can fail late, after a new
      // sign-in. Only the first refusal of the current session acts.
      final String? token = await tokenStorage.getToken();
      if (token == null || authorization != 'Bearer $token') return;
      // Unsent work stays, for when the same person signs in again.
      await tokenStorage.clearToken();
      await navigatorKey.currentState?.pushNamedAndRemoveUntil(
        '/signup',
        (_) => false,
        arguments: <String, dynamic>{'isLogin': true},
      );
    },
  );
  final authRepository = AuthRepository(
    dio,
    tokenStorage,
    onSignedIn: sessionRepository.startFor,
  );
  final accountRepository = AccountRepository(dio);
  final chatRepository = ChatRepository(dio);
  final jobsRepository = JobsRepository(dio, dbHelper);
  final safetyRepository = SafetyRepository(dio);
  final suburbsRepository = SuburbsRepository(dio);
  final workersRepository = WorkersRepository(dio, dbHelper);
  final workScreenRepository = WorkScreenRepository(dio, dbHelper);

  // Offline work (on-site price, photos) is saved first and sent when
  // there's signal; the scheduler decides when (APP-002).
  final outbox = SqliteOutbox(dbHelper);
  final syncService = SyncService(outbox, dio);
  final syncScheduler = SyncScheduler(syncService);
  final jobWorkRepository = JobWorkRepository(
    outbox,
    onQueued: syncScheduler.nudge,
    photoDirectory: photoDirectory,
  );
  syncScheduler.start();

  final String? signedInRole = await sessionRepository.savedRole();

  runApp(
    MyApp(
      navigatorKey: navigatorKey,
      signedInRole: signedInRole,
      sessionRepository: sessionRepository,
      authRepository: authRepository,
      accountRepository: accountRepository,
      chatRepository: chatRepository,
      jobsRepository: jobsRepository,
      safetyRepository: safetyRepository,
      suburbsRepository: suburbsRepository,
      workersRepository: workersRepository,
      workScreenRepository: workScreenRepository,
      jobWorkRepository: jobWorkRepository,
      syncService: syncService,
    ),
  );
}

class MyApp extends StatelessWidget {
  final GlobalKey<NavigatorState>? navigatorKey;

  /// Opens the app where the signed-in person left off; null shows Welcome.
  final String? signedInRole;
  final SessionRepository sessionRepository;
  final AuthRepository authRepository;
  final AccountRepository accountRepository;
  final ChatRepository chatRepository;
  final JobsRepository jobsRepository;
  final SafetyRepository safetyRepository;
  final SuburbsRepository suburbsRepository;
  final WorkersRepository workersRepository;
  final WorkScreenRepository workScreenRepository;
  final JobWorkRepository jobWorkRepository;
  final SyncService syncService;

  const MyApp({
    super.key,
    this.navigatorKey,
    this.signedInRole,
    required this.sessionRepository,
    required this.authRepository,
    required this.accountRepository,
    required this.chatRepository,
    required this.jobsRepository,
    required this.safetyRepository,
    required this.suburbsRepository,
    required this.workersRepository,
    required this.workScreenRepository,
    required this.jobWorkRepository,
    required this.syncService,
  });

  @override
  Widget build(BuildContext context) {
    return MultiRepositoryProvider(
      providers: [
        RepositoryProvider<AuthRepository>.value(value: authRepository),
        RepositoryProvider<SessionRepository>.value(value: sessionRepository),
        RepositoryProvider<AccountRepository>.value(value: accountRepository),
        RepositoryProvider<ChatRepository>.value(value: chatRepository),
        RepositoryProvider<JobsRepository>.value(value: jobsRepository),
        RepositoryProvider<SafetyRepository>.value(value: safetyRepository),
        RepositoryProvider<SuburbsRepository>.value(value: suburbsRepository),
        RepositoryProvider<WorkersRepository>.value(value: workersRepository),
        RepositoryProvider<WorkScreenRepository>.value(
          value: workScreenRepository,
        ),
        RepositoryProvider<JobWorkRepository>.value(value: jobWorkRepository),
        RepositoryProvider<SyncService>.value(value: syncService),
      ],
      child: MaterialApp(
        title: 'Maritcho',
        theme: AppTheme.lightTheme,
        navigatorKey: navigatorKey,
        onGenerateInitialRoutes: (_) => [
          onGenerateRoute(
            RouteSettings(
              name: signedInRole == null ? '/' : '/shell',
              arguments: signedInRole,
            ),
          )!,
        ],
        onGenerateRoute: onGenerateRoute,
      ),
    );
  }
}

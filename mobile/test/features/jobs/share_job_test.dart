import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:mobile/core/storage/database_helper.dart';
import 'package:mobile/features/jobs/data/models/open_job.dart';
import 'package:mobile/features/jobs/data/repositories/jobs_repository.dart';
import 'package:mobile/features/jobs/presentation/pages/job_detail_page.dart';

void main() {
  testWidgets('the share button really copies the link', (tester) async {
    String? copied;
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
      SystemChannels.platform,
      (MethodCall call) async {
        if (call.method == 'Clipboard.setData') {
          copied = (call.arguments as Map<Object?, Object?>)['text'] as String?;
        }
        return null;
      },
    );
    await tester.pumpWidget(
      RepositoryProvider<JobsRepository>.value(
        value: JobsRepository(Dio(), DatabaseHelper()),
        child: const MaterialApp(
          home: JobDetailPage(
            job: OpenJob(
              jobId: 'job-1',
              trade: 'PLUMBING',
              suburb: 'Hillside',
              budgetAmount: 40,
              problemDescription: 'Leaking tap',
              distanceBand: 'SAME_SUBURB',
              distanceKm: 1,
            ),
          ),
        ),
      ),
    );
    await tester.tap(find.byTooltip('Copy job link'));
    await tester.pump();
    expect(copied, endsWith('/j/job-1'));
    await tester.pumpAndSettle(const Duration(seconds: 5));
  });
}

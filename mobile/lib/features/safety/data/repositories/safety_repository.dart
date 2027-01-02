import 'package:dio/dio.dart';

import 'package:mobile/core/error/failure.dart';
import 'package:mobile/core/error/result.dart';
import 'package:mobile/features/safety/data/models/blocked_person.dart';
import 'package:mobile/features/safety/data/models/person_target.dart';
import 'package:mobile/features/safety/data/models/report_reason.dart';

/// Reporting and blocking people (ADR-016, ADR-019). Never queued for later:
/// the person must know whether it was sent.
class SafetyRepository {
  final Dio _dio;

  SafetyRepository(this._dio);

  Future<Result<void, Failure>> report(
    PersonTarget target, {
    required ReportReason reason,
    String? details,
  }) {
    final Map<String, dynamic> words = <String, dynamic>{
      'reason': reason.code,
      'details': ?details,
    };
    return _call(() async {
      if (target.isHired) {
        await _dio.post<Object?>('/jobs/${target.jobId}/report', data: words);
        return;
      }
      await _dio.post<Object?>(
        '/reports',
        data: <String, dynamic>{
          ...words,
          if (!target.isClient) 'person_id': target.personId,
          'job_id': ?target.jobId,
        },
      );
    });
  }

  Future<Result<void, Failure>> block(PersonTarget target) {
    return _call(() async {
      await _dio.post<Object?>(
        '/blocks',
        data: target.isClient
            ? <String, dynamic>{'job_id': target.jobId}
            : <String, dynamic>{'person_id': target.personId},
      );
    });
  }

  Future<Result<void, Failure>> unblock(String personId) {
    return _call(() async {
      await _dio.delete<Object?>('/blocks/$personId');
    });
  }

  Future<Result<List<BlockedPerson>, Failure>> listBlocked() {
    return _call(() async {
      final Response<List<dynamic>> response = await _dio.get<List<dynamic>>(
        '/blocks',
      );
      return (response.data ?? <dynamic>[])
          .map(
            (dynamic item) =>
                BlockedPerson.fromJson(item as Map<String, dynamic>),
          )
          .toList();
    });
  }

  Future<Result<T, Failure>> _call<T>(Future<T> Function() request) async {
    try {
      return Ok(await request());
    } on DioException catch (error) {
      final Object? data = error.response?.data;
      final Object? detail = data is Map ? data['detail'] : null;
      return Error(
        NetworkFailure(
          message: detail is String
              ? detail
              : "That didn't send. Check your connection and try again.",
          exception: error,
        ),
      );
    } on Object catch (error) {
      return Error(
        UnknownFailure(
          message: 'Something went wrong. Try again.',
          exception: error is Exception ? error : Exception(error.toString()),
        ),
      );
    }
  }
}

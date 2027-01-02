import 'package:dio/dio.dart';

/// Reports that the server no longer accepts the session: it expired, or the
/// account was frozen or deleted. Only the server's own 401 counts; no signal
/// or a server fault never signs anyone out.
class SessionExpiryInterceptor extends Interceptor {
  /// Gets the refused `Authorization` value: by now someone may have signed in
  /// again, and a late answer must not sign them out.
  final Future<void> Function(String authorization) _onExpired;

  SessionExpiryInterceptor(this._onExpired);

  @override
  Future<void> onError(
    DioException err,
    ErrorInterceptorHandler handler,
  ) async {
    final RequestOptions request = err.requestOptions;
    final Object? authorization = request.headers['Authorization'];
    // Signing in answers 401 for a wrong password.
    final bool isSigningIn = request.path.startsWith('/session');
    if (err.response?.statusCode == 401 &&
        authorization is String &&
        !isSigningIn) {
      await _onExpired(authorization);
    }
    handler.next(err);
  }
}

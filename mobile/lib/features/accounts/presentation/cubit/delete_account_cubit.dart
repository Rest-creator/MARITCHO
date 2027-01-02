import 'package:flutter_bloc/flutter_bloc.dart';

import 'package:mobile/core/error/failure.dart';
import 'package:mobile/core/error/result.dart';
import 'package:mobile/features/accounts/data/repositories/account_repository.dart';
import 'package:mobile/features/accounts/data/repositories/session_repository.dart';
import 'package:mobile/features/accounts/presentation/cubit/delete_account_state.dart';

class DeleteAccountCubit extends Cubit<DeleteAccountState> {
  final AccountRepository _accounts;
  final SessionRepository _session;

  DeleteAccountCubit(this._accounts, this._session)
    : super(const DeleteAccountState());

  Future<void> delete(String password) async {
    if (state.isDeleting || state.isDeleted) return;
    emit(const DeleteAccountState(isDeleting: true));
    final Result<void, Failure> result = await _accounts.deleteAccount(
      password,
    );
    // Even if the page is gone: this phone must not keep a deleted person's data.
    if (result.isOk) await _session.signOut();
    if (isClosed) return;
    emit(
      result.isOk
          ? const DeleteAccountState(isDeleted: true)
          : DeleteAccountState(errorMessage: result.errorValue.message),
    );
  }
}

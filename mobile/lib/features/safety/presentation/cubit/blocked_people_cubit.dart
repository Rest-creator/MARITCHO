import 'package:flutter_bloc/flutter_bloc.dart';

import 'package:mobile/core/error/failure.dart';
import 'package:mobile/core/error/result.dart';
import 'package:mobile/features/safety/data/models/blocked_person.dart';
import 'package:mobile/features/safety/data/repositories/safety_repository.dart';
import 'package:mobile/features/safety/presentation/cubit/blocked_people_state.dart';

class BlockedPeopleCubit extends Cubit<BlockedPeopleState> {
  final SafetyRepository _repository;

  BlockedPeopleCubit(this._repository) : super(const BlockedPeopleState());

  Future<void> load() async {
    emit(BlockedPeopleState(isLoading: true, people: state.people));
    final Result<List<BlockedPerson>, Failure> result = await _repository
        .listBlocked();
    if (isClosed) return;
    result.match(
      onOk: (List<BlockedPerson> people) =>
          emit(BlockedPeopleState(people: people)),
      onError: _fail,
    );
  }

  Future<void> unblock(String personId) async {
    emit(BlockedPeopleState(isLoading: true, people: state.people));
    final Result<void, Failure> result = await _repository.unblock(personId);
    if (isClosed) return;
    result.match(
      onOk: (_) => emit(
        BlockedPeopleState(
          people: state.people
              .where((BlockedPerson person) => person.personId != personId)
              .toList(),
        ),
      ),
      onError: _fail,
    );
  }

  void _fail(Failure failure) => emit(
    BlockedPeopleState(people: state.people, errorMessage: failure.message),
  );
}

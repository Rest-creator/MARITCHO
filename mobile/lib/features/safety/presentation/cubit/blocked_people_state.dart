import 'package:equatable/equatable.dart';

import 'package:mobile/features/safety/data/models/blocked_person.dart';

class BlockedPeopleState extends Equatable {
  final bool isLoading;
  final List<BlockedPerson> people;
  final String? errorMessage;

  const BlockedPeopleState({
    this.isLoading = false,
    this.people = const <BlockedPerson>[],
    this.errorMessage,
  });

  @override
  List<Object?> get props => [isLoading, people, errorMessage];
}

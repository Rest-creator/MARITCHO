import 'package:equatable/equatable.dart';

class DeleteAccountState extends Equatable {
  final bool isDeleting;
  final bool isDeleted;
  final String? errorMessage;

  const DeleteAccountState({
    this.isDeleting = false,
    this.isDeleted = false,
    this.errorMessage,
  });

  @override
  List<Object?> get props => [isDeleting, isDeleted, errorMessage];
}

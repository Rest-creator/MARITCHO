import 'package:equatable/equatable.dart';

class SafetyState extends Equatable {
  final bool isBusy;
  final bool isReported;
  final bool isBlocked;

  /// Blocked just now, in this sheet: the screen behind it has changed.
  final bool hasJustBlocked;
  final String? errorMessage;

  const SafetyState({
    this.isBusy = false,
    this.isReported = false,
    this.isBlocked = false,
    this.hasJustBlocked = false,
    this.errorMessage,
  });

  /// The error is dropped unless a new one is given.
  SafetyState copyWith({
    bool? isBusy,
    bool? isReported,
    bool? isBlocked,
    bool? hasJustBlocked,
    String? errorMessage,
  }) {
    return SafetyState(
      isBusy: isBusy ?? this.isBusy,
      isReported: isReported ?? this.isReported,
      isBlocked: isBlocked ?? this.isBlocked,
      hasJustBlocked: hasJustBlocked ?? this.hasJustBlocked,
      errorMessage: errorMessage,
    );
  }

  @override
  List<Object?> get props => [
    isBusy,
    isReported,
    isBlocked,
    hasJustBlocked,
    errorMessage,
  ];
}

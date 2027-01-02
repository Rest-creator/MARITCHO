import 'package:flutter/material.dart';

import 'package:mobile/core/theme/app_theme.dart';
import 'package:mobile/features/safety/data/models/person_target.dart';
import 'package:mobile/features/safety/presentation/widgets/safety_sheet.dart';

/// A quiet way to report or block someone, wherever their words or photos
/// are shown.
class SafetyButton extends StatelessWidget {
  final PersonTarget target;

  /// Leave or reload a screen that changes once they're blocked.
  final VoidCallback? onBlocked;

  const SafetyButton({super.key, required this.target, this.onBlocked});

  @override
  Widget build(BuildContext context) {
    return TextButton.icon(
      style: TextButton.styleFrom(foregroundColor: AppTheme.textMuted),
      icon: const Icon(Icons.flag_outlined, size: 18),
      label: const Text('Report or block'),
      onPressed: () async {
        final bool hasBlocked = await SafetySheet.show(context, target);
        if (!context.mounted) return;
        if (hasBlocked) onBlocked?.call();
      },
    );
  }
}

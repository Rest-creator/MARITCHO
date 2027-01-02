import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import 'package:mobile/core/theme/app_theme.dart';
import 'package:mobile/features/accounts/data/repositories/session_repository.dart';
import 'package:mobile/features/accounts/presentation/widgets/legal_links.dart';

/// Legal pages, sign out and delete account, at the end of the account page.
class SessionCard extends StatelessWidget {
  const SessionCard({super.key});

  Future<void> _signOut(BuildContext context) async {
    final SessionRepository session = context.read<SessionRepository>();
    final NavigatorState navigator = Navigator.of(context);
    final int unsent = await session.unsentCount();
    if (!context.mounted) return;
    if (unsent > 0) {
      final bool? isSure = await showDialog<bool>(
        context: context,
        builder: (BuildContext dialog) => AlertDialog(
          title: const Text('Some work is not sent yet'),
          content: const Text(
            'This phone has prices or photos that Maritcho has not received. '
            'If you sign out now, they are lost. Connect first to send them.',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(dialog).pop(false),
              child: const Text('Stay signed in'),
            ),
            TextButton(
              onPressed: () => Navigator.of(dialog).pop(true),
              child: const Text('Sign out anyway'),
            ),
          ],
        ),
      );
      if (isSure != true) return;
    }
    await session.signOut();
    await navigator.pushNamedAndRemoveUntil('/', (_) => false);
  }

  @override
  Widget build(BuildContext context) {
    return Card(
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: AppTheme.lightBlueGray.withValues(alpha: 0.5)),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            LegalLinks(color: Theme.of(context).colorScheme.onSurface),
            const SizedBox(height: 8),
            OutlinedButton.icon(
              icon: const Icon(Icons.logout),
              label: const Text('Sign out'),
              onPressed: () => _signOut(context),
            ),
            const SizedBox(height: 8),
            TextButton(
              onPressed: () =>
                  Navigator.of(context).pushNamed('/delete-account'),
              style: TextButton.styleFrom(
                foregroundColor: Theme.of(context).colorScheme.error,
              ),
              child: const Text('Delete my account'),
            ),
          ],
        ),
      ),
    );
  }
}

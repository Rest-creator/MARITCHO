import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import 'package:mobile/features/accounts/data/repositories/account_repository.dart';
import 'package:mobile/features/accounts/data/repositories/session_repository.dart';
import 'package:mobile/features/accounts/presentation/cubit/delete_account_cubit.dart';
import 'package:mobile/features/accounts/presentation/cubit/delete_account_state.dart';

/// Says what goes and what stays, then asks for the password once more
/// (ADR-018). Keep the words in step with the website's `/delete-account`.
class DeleteAccountPage extends StatefulWidget {
  const DeleteAccountPage({super.key});

  @override
  State<DeleteAccountPage> createState() => _DeleteAccountPageState();
}

class _DeleteAccountPageState extends State<DeleteAccountPage> {
  final TextEditingController _password = TextEditingController();

  @override
  void dispose() {
    _password.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final ThemeData theme = Theme.of(context);
    return BlocProvider<DeleteAccountCubit>(
      create: (BuildContext context) => DeleteAccountCubit(
        context.read<AccountRepository>(),
        context.read<SessionRepository>(),
      ),
      child: Scaffold(
        appBar: AppBar(title: const Text('Delete my account')),
        body: BlocConsumer<DeleteAccountCubit, DeleteAccountState>(
          listener: (BuildContext context, DeleteAccountState state) {
            if (!state.isDeleted) return;
            ScaffoldMessenger.of(context).showSnackBar(
              const SnackBar(content: Text('Your account is deleted.')),
            );
            Navigator.of(context).pushNamedAndRemoveUntil('/', (_) => false);
          },
          builder: (BuildContext context, DeleteAccountState state) {
            return ListView(
              padding: const EdgeInsets.all(20),
              children: [
                Text(
                  'This can\'t be undone.',
                  style: theme.textTheme.titleLarge,
                ),
                const SizedBox(height: 12),
                const Text(
                  'We erase your name, phone number, password, ID and police '
                  'clearance, photos, messages, skills, references and the '
                  'addresses of your jobs. Jobs you posted that nobody was '
                  'hired for are cancelled.',
                ),
                const SizedBox(height: 12),
                const Text(
                  'Finished jobs, reviews and commission records stay, under '
                  '"Former member", because they belong to the other person '
                  'too.',
                ),
                const SizedBox(height: 20),
                TextField(
                  controller: _password,
                  obscureText: true,
                  enabled: !state.isDeleting,
                  onChanged: (_) => setState(() {}),
                  decoration: const InputDecoration(
                    labelText: 'Your password',
                    border: OutlineInputBorder(),
                  ),
                ),
                if (state.errorMessage != null) ...[
                  const SizedBox(height: 12),
                  Text(
                    state.errorMessage!,
                    style: TextStyle(color: theme.colorScheme.error),
                  ),
                ],
                const SizedBox(height: 20),
                FilledButton(
                  style: FilledButton.styleFrom(
                    backgroundColor: theme.colorScheme.error,
                    foregroundColor: theme.colorScheme.onError,
                  ),
                  onPressed: state.isDeleting || _password.text.isEmpty
                      ? null
                      : () => context.read<DeleteAccountCubit>().delete(
                          _password.text,
                        ),
                  child: Text(
                    state.isDeleting ? 'Deleting…' : 'Delete my account',
                  ),
                ),
              ],
            );
          },
        ),
      ),
    );
  }
}

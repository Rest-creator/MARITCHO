import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import 'package:mobile/core/theme/app_theme.dart';
import 'package:mobile/features/safety/data/models/blocked_person.dart';
import 'package:mobile/features/safety/data/repositories/safety_repository.dart';
import 'package:mobile/features/safety/presentation/cubit/blocked_people_cubit.dart';
import 'package:mobile/features/safety/presentation/cubit/blocked_people_state.dart';

/// Whom you blocked, and the way to undo it.
class BlockedPeopleCard extends StatelessWidget {
  const BlockedPeopleCard({super.key});

  @override
  Widget build(BuildContext context) {
    return BlocProvider<BlockedPeopleCubit>(
      create: (BuildContext context) =>
          BlockedPeopleCubit(context.read<SafetyRepository>())..load(),
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: BlocBuilder<BlockedPeopleCubit, BlockedPeopleState>(
            builder: _buildContent,
          ),
        ),
      ),
    );
  }

  Widget _buildContent(BuildContext context, BlockedPeopleState state) {
    final BlockedPeopleCubit cubit = context.read<BlockedPeopleCubit>();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: <Widget>[
        Text('Blocked people', style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: 8),
        if (state.errorMessage case final String message) ...<Widget>[
          Text(message, style: const TextStyle(color: AppTheme.danger)),
          TextButton(onPressed: cubit.load, child: const Text('Try again')),
        ] else if (state.people.isEmpty)
          Text(state.isLoading ? 'Loading…' : "You haven't blocked anyone."),
        for (final BlockedPerson person in state.people)
          Row(
            children: <Widget>[
              Expanded(child: Text(person.label)),
              TextButton(
                onPressed: state.isLoading
                    ? null
                    : () => cubit.unblock(person.personId),
                child: const Text('Unblock'),
              ),
            ],
          ),
      ],
    );
  }
}

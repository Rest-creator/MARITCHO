import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import 'package:mobile/features/safety/presentation/cubit/safety_cubit.dart';
import 'package:mobile/features/safety/presentation/cubit/safety_state.dart';

/// Block, or take the block off again.
class BlockSection extends StatelessWidget {
  final String name;
  final SafetyState state;

  const BlockSection({super.key, required this.name, required this.state});

  @override
  Widget build(BuildContext context) {
    final SafetyCubit cubit = context.read<SafetyCubit>();
    final bool canUnblock = cubit.target.personId != null;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: <Widget>[
        Text(
          state.isBlocked
              ? 'You blocked $name. You can undo it on your Account page.'
              : "If you block $name, you can't message or hire each other, and "
                    "you won't see each other's jobs or profile. We don't tell "
                    'them. A job already booked carries on.',
          style: Theme.of(context).textTheme.bodyMedium,
        ),
        const SizedBox(height: 12),
        if (!state.isBlocked)
          OutlinedButton(
            onPressed: state.isBusy ? null : cubit.block,
            child: Text('Block $name'),
          )
        else if (canUnblock)
          OutlinedButton(
            onPressed: state.isBusy ? null : cubit.unblock,
            child: Text('Unblock $name'),
          ),
      ],
    );
  }
}

import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import 'package:mobile/features/messaging/presentation/cubit/chat_people_cubit.dart';
import 'package:mobile/features/safety/data/models/person_target.dart';
import 'package:mobile/features/safety/presentation/widgets/safety_sheet.dart';

/// Report or block the people in a chat, from its top bar.
class ChatSafetyMenu extends StatelessWidget {
  final VoidCallback onBlocked;

  const ChatSafetyMenu({super.key, required this.onBlocked});

  @override
  Widget build(BuildContext context) {
    return BlocBuilder<ChatPeopleCubit, List<PersonTarget>>(
      builder: (BuildContext context, List<PersonTarget> people) {
        if (people.isEmpty) return const SizedBox.shrink();
        return PopupMenuButton<PersonTarget>(
          icon: const Icon(Icons.flag_outlined),
          tooltip: 'Report or block',
          onSelected: (PersonTarget target) async {
            final bool hasBlocked = await SafetySheet.show(context, target);
            if (!context.mounted) return;
            if (hasBlocked) onBlocked();
          },
          itemBuilder: (_) => <PopupMenuEntry<PersonTarget>>[
            for (final PersonTarget target in people)
              PopupMenuItem<PersonTarget>(
                value: target,
                child: Text('Report or block ${target.name}'),
              ),
          ],
        );
      },
    );
  }
}

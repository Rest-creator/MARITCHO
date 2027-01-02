import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import 'package:mobile/core/theme/app_theme.dart';
import 'package:mobile/features/safety/data/models/person_target.dart';
import 'package:mobile/features/safety/data/models/report_reason.dart';
import 'package:mobile/features/safety/data/repositories/safety_repository.dart';
import 'package:mobile/features/safety/presentation/cubit/safety_cubit.dart';
import 'package:mobile/features/safety/presentation/cubit/safety_state.dart';
import 'package:mobile/features/safety/presentation/widgets/block_section.dart';

/// Tell Maritcho about someone, or keep them away (ADR-016, ADR-019).
class SafetySheet extends StatefulWidget {
  final PersonTarget target;

  const SafetySheet({super.key, required this.target});

  /// True when the person was blocked here.
  static Future<bool> show(BuildContext context, PersonTarget target) async {
    final SafetyCubit cubit = SafetyCubit(
      context.read<SafetyRepository>(),
      target: target,
    )..load();
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      backgroundColor: AppTheme.colorSheet,
      builder: (_) => BlocProvider<SafetyCubit>.value(
        value: cubit,
        child: SafetySheet(target: target),
      ),
    );
    final bool hasBlocked = cubit.state.hasJustBlocked;
    await cubit.close();
    return hasBlocked;
  }

  @override
  State<SafetySheet> createState() => _SafetySheetState();
}

class _SafetySheetState extends State<SafetySheet> {
  final TextEditingController _details = TextEditingController();
  ReportReason? _reason;

  @override
  void dispose() {
    _details.dispose();
    super.dispose();
  }

  bool get _canSend =>
      _reason != null &&
      (_reason != ReportReason.other || _details.text.trim().isNotEmpty);

  @override
  Widget build(BuildContext context) {
    final TextTheme text = Theme.of(context).textTheme;
    return BlocBuilder<SafetyCubit, SafetyState>(
      builder: (BuildContext context, SafetyState state) {
        return SingleChildScrollView(
          padding: EdgeInsets.fromLTRB(
            20,
            20,
            20,
            20 + MediaQuery.viewInsetsOf(context).bottom,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: <Widget>[
              Text(
                'Report or block ${widget.target.name}',
                style: text.titleMedium,
              ),
              const SizedBox(height: 8),
              if (state.isReported)
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 12),
                  child: Text(
                    "Maritcho has your report. We'll look into it.",
                    style: text.bodyLarge,
                  ),
                )
              else
                ..._reportForm(context, state),
              if (state.errorMessage case final String message)
                Padding(
                  padding: const EdgeInsets.only(top: 12),
                  child: Text(
                    message,
                    style: const TextStyle(color: AppTheme.danger),
                  ),
                ),
              const Divider(height: 32, color: AppTheme.line),
              BlockSection(name: widget.target.name, state: state),
            ],
          ),
        );
      },
    );
  }

  List<Widget> _reportForm(BuildContext context, SafetyState state) {
    return <Widget>[
      RadioGroup<ReportReason>(
        groupValue: _reason,
        onChanged: (ReportReason? reason) => setState(() => _reason = reason),
        child: Column(
          children: <Widget>[
            for (final ReportReason reason in widget.target.reasons)
              RadioListTile<ReportReason>(
                contentPadding: EdgeInsets.zero,
                value: reason,
                title: Text(reason.label),
              ),
          ],
        ),
      ),
      TextField(
        controller: _details,
        maxLines: 2,
        maxLength: 1000,
        onChanged: (_) => setState(() {}),
        decoration: InputDecoration(
          labelText: _reason == ReportReason.other
              ? 'What happened?'
              : 'Anything to add? (optional)',
          border: const OutlineInputBorder(),
        ),
      ),
      const SizedBox(height: 8),
      ElevatedButton(
        onPressed: _canSend && !state.isBusy
            ? () => context.read<SafetyCubit>().report(_reason!, _details.text)
            : null,
        child: const Text('Send report'),
      ),
    ];
  }
}

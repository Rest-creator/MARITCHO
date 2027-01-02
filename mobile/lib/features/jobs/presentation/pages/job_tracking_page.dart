import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import 'package:mobile/core/theme/app_theme.dart';
import 'package:mobile/features/safety/data/models/person_target.dart';
import 'package:mobile/features/safety/presentation/widgets/safety_button.dart';

import '../../data/models/job.dart';
import '../../data/repositories/jobs_repository.dart';
import '../cubit/job_tracking_cubit.dart';
import '../cubit/job_tracking_state.dart';
import '../widgets/dispute_sheet.dart';
import '../widgets/review_panel.dart';

/// Ports JobTracking screen with status, in-job messaging, dispute sheet,
/// completion confirmation, and structured review (stars + tags).
class JobTrackingPage extends StatelessWidget {
  final Job job;

  const JobTrackingPage({super.key, required this.job});

  @override
  Widget build(BuildContext context) {
    return BlocProvider(
      create: (ctx) =>
          JobTrackingCubit(ctx.read<JobsRepository>())..refresh(job.id),
      child: _JobTrackingView(job: job),
    );
  }
}

class _JobTrackingView extends StatefulWidget {
  final Job job;

  const _JobTrackingView({required this.job});

  @override
  State<_JobTrackingView> createState() => _JobTrackingViewState();
}

class _JobTrackingViewState extends State<_JobTrackingView> {
  final _whatWasDoneController = TextEditingController();
  final _commentController = TextEditingController();
  final ReviewDraft _reviewDraft = ReviewDraft();

  late Job _job = widget.job;
  late bool _isDisputed = _job.status == 'DISPUTED';

  @override
  void dispose() {
    _whatWasDoneController.dispose();
    _commentController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text(_job.trade),
        actions: [
          IconButton(
            icon: const Icon(Icons.chat_bubble_outline),
            tooltip: 'Open Chat',
            onPressed: () {
              Navigator.of(context).pushNamed(
                '/chat',
                arguments: {'jobId': _job.id, 'jobTitle': _job.trade},
              );
            },
          ),
        ],
      ),
      body: BlocConsumer<JobTrackingCubit, JobTrackingState>(
        listener: (context, state) {
          if (!mounted) return;

          if (state is JobTrackingRefreshed) {
            setState(() {
              _job = state.job;
              _isDisputed = state.job.status == 'DISPUTED';
            });
          } else if (state is JobTrackingRefreshFailure) {
            ScaffoldMessenger.of(context).showSnackBar(
              const SnackBar(
                content: Text(
                  "Couldn't check for changes. Pull down to try again.",
                ),
              ),
            );
          } else if (state is JobTrackingSuccess) {
            _submitPostCompletionReview();
            ScaffoldMessenger.of(context).showSnackBar(
              const SnackBar(content: Text('Job confirmed done.')),
            );
            Navigator.of(context).popUntil((route) => route.isFirst);
          } else if (state is JobTrackingFailure) {
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Text(state.errorMessage),
                backgroundColor: Colors.red,
              ),
            );
          }
        },
        builder: (context, state) {
          final isSubmitting = state is JobTrackingSubmitting;
          final canComplete = _job.status == 'IN_PROGRESS' && !_isDisputed;

          return RefreshIndicator(
            onRefresh: () => context.read<JobTrackingCubit>().refresh(_job.id),
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: ListView(
                physics: const AlwaysScrollableScrollPhysics(),
                children: [
                  _buildStatusBanner(),
                  const SizedBox(height: 12),
                  Text('Location: ${_job.suburb}'),
                  if (_job.quoteAmount case final price?) ...[
                    const SizedBox(height: 4),
                    Text('Price: US\$${price.toStringAsFixed(2)}'),
                  ],
                  const SizedBox(height: 16),
                  Card(
                    child: ListTile(
                      leading: const Icon(Icons.chat, color: Colors.blueGrey),
                      title: const Text('Message worker'),
                      subtitle: const Text(
                        'Discuss job, arrival or instructions',
                      ),
                      trailing: const Icon(Icons.chevron_right),
                      onTap: () {
                        Navigator.of(context).pushNamed(
                          '/chat',
                          arguments: {'jobId': _job.id, 'jobTitle': _job.trade},
                        );
                      },
                    ),
                  ),
                  const SizedBox(height: 20),
                  if (canComplete) ...[
                    TextField(
                      controller: _whatWasDoneController,
                      decoration: const InputDecoration(
                        labelText: 'What was done',
                        hintText: 'e.g. Fixed leaking sink pipe under counter',
                        border: OutlineInputBorder(),
                      ),
                    ),
                    const SizedBox(height: 16),
                    ReviewPanel(
                      draft: _reviewDraft,
                      onChanged: (updated) {
                        setState(() {});
                      },
                    ),
                    const SizedBox(height: 12),
                    TextField(
                      controller: _commentController,
                      decoration: const InputDecoration(
                        labelText: 'Review comment (Optional)',
                        hintText: 'Any words for the worker...',
                        border: OutlineInputBorder(),
                      ),
                    ),
                    const SizedBox(height: 20),
                    ElevatedButton(
                      style: ElevatedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(vertical: 14),
                        backgroundColor: AppTheme.primaryBlueGray,
                        foregroundColor: Colors.white,
                      ),
                      onPressed: isSubmitting ? null : _confirmDone,
                      child: isSubmitting
                          ? const CircularProgressIndicator(color: Colors.white)
                          : const Text(
                              'Confirm Done',
                              style: TextStyle(fontWeight: FontWeight.bold),
                            ),
                    ),
                    const SizedBox(height: 16),
                    Center(
                      child: TextButton.icon(
                        style: TextButton.styleFrom(
                          foregroundColor: Colors.red.shade700,
                        ),
                        icon: const Icon(Icons.warning_amber),
                        label: const Text(
                          "Something's not right? Raise concern",
                        ),
                        onPressed: () {
                          DisputeSheet.show(
                            context,
                            jobId: _job.id,
                            jobsRepository: context.read<JobsRepository>(),
                            onDisputeRaised: () {
                              setState(() {
                                _isDisputed = true;
                              });
                              ScaffoldMessenger.of(context).showSnackBar(
                                const SnackBar(
                                  content: Text('The worker has been told.'),
                                ),
                              );
                            },
                          );
                        },
                      ),
                    ),
                  ] else if (_isDisputed) ...[
                    Container(
                      padding: const EdgeInsets.all(16),
                      decoration: BoxDecoration(
                        color: Colors.red.shade50,
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: Colors.red.shade200),
                      ),
                      child: Row(
                        children: [
                          Icon(Icons.lock, color: Colors.red.shade700),
                          const SizedBox(width: 12),
                          const Expanded(
                            child: Text(
                              'The worker has been asked to put this right. Pay them once you are happy with the work.',
                              style: TextStyle(fontSize: 13),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ] else ...[
                    Text(switch (_job.status) {
                      'COMPLETED' => 'You signed this job off.',
                      'CANCELLED' =>
                        'Maritcho ended this job before it was signed off.',
                      _ => 'The worker confirms the price on site. Pay them once the work is done. Pull down to check for the price.',
                    }),
                  ],
                  if (_job.workerId case final String workerId) ...[
                    const SizedBox(height: 16),
                    SafetyButton(
                      target: PersonTarget.worker(
                        personId: workerId,
                        jobId: _job.id,
                        name: 'the worker',
                        isHired: true,
                      ),
                    ),
                  ],
                ],
              ),
            ),
          );
        },
      ),
    );
  }

  Widget _buildStatusBanner() {
    final statusText = _isDisputed ? 'DISPUTED' : _job.status;
    final color = _isDisputed ? Colors.red.shade700 : AppTheme.primaryBlueGray;

    return Row(
      children: [
        Text('Status: ', style: Theme.of(context).textTheme.titleMedium),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
          decoration: BoxDecoration(
            color: color.withValues(alpha: 0.1),
            borderRadius: BorderRadius.circular(8),
          ),
          child: Text(
            statusText,
            style: TextStyle(color: color, fontWeight: FontWeight.bold),
          ),
        ),
      ],
    );
  }

  void _confirmDone() {
    final whatDone = _whatWasDoneController.text.trim();
    if (whatDone.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please describe what was done.')),
      );
      return;
    }

    context.read<JobTrackingCubit>().completeJob(
      jobId: _job.id,
      whatWasDone: whatDone,
      clientWords: _commentController.text.isNotEmpty
          ? _commentController.text
          : null,
    );
  }

  void _submitPostCompletionReview() {
    final repo = context.read<JobsRepository>();
    repo.submitReview(
      jobId: _job.id,
      rating: _reviewDraft.rating,
      tags: _reviewDraft.tags,
      comment: _commentController.text.isNotEmpty
          ? _commentController.text
          : null,
    );
  }
}

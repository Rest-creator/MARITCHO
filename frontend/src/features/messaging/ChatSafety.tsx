"use client";

import type { Job, Message } from "@/core/api/schemas";
import { SafetyButton } from "@/features/safety/SafetyButton";
import { useWorkerProfile } from "@/features/workers/hooks";

type Props = { job: Job; messages: readonly Message[]; userId: string | undefined };

function WorkerSafety({ jobId, workerId }: { jobId: string; workerId: string }) {
  const name = useWorkerProfile(workerId).data?.display_name?.split(" ")[0] ?? "this worker";
  return (
    <div className="row row--between">
      <span className="meta truncate">{name}</span>
      <SafetyButton
        target={{ about: "worker", personId: workerId, jobId }}
        otherName={name}
        className="btn btn--sm btn--ghost"
      />
    </div>
  );
}

/** Report or block the other side of a chat. Several workers can write on an open job. */
export function ChatSafety({ job, messages, userId }: Props) {
  if (userId !== job.buyer_id) {
    return (
      <div className="row row--between">
        <span className="meta">The client</span>
        <SafetyButton
          target={{ about: "client", jobId: job.id, personId: job.buyer_id }}
          otherName="the client"
          className="btn btn--sm btn--ghost"
        />
      </div>
    );
  }
  const workers = new Set(messages.map((message) => message.sender_id));
  if (job.worker_id !== null) workers.add(job.worker_id);
  workers.delete(job.buyer_id);
  return [...workers].map((workerId) => (
    <WorkerSafety key={workerId} jobId={job.id} workerId={workerId} />
  ));
}

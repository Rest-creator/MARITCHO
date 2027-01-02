/** One piece of hired work: an ordinary job or a crew job. */
export type WorkRef = { jobId: string } | { crewOrderId: string };

/** Its address on the backend, e.g. "/jobs/<id>". */
export function workPath(work: WorkRef): string {
  return "jobId" in work
    ? `/jobs/${encodeURIComponent(work.jobId)}`
    : `/crew-orders/${encodeURIComponent(work.crewOrderId)}`;
}

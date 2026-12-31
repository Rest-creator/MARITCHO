/** Central query-key factory so invalidation never drifts from the reads. */
export const queryKeys = {
  session: ["session"] as const,
  myJobs: ["jobs", "mine"] as const,
  job: (jobId: string) => ["jobs", "detail", jobId] as const,
  matches: (jobId: string) => ["jobs", "matches", jobId] as const,
  record: (jobId: string) => ["jobs", "record", jobId] as const,
  disputes: (jobId: string) => ["jobs", "disputes", jobId] as const,
  openJobs: ["jobs", "open"] as const,
  openJobsSearch: (query: string) => ["jobs", "open", "search", query] as const,
  jobSearch: (query: string, trade: string = "", suburb: string = "") =>
    ["jobs", "search", query, trade, suburb] as const,
  skillSearch: (query: string) => ["jobs", "search-skills", query] as const,
  assignedJobs: ["jobs", "assigned"] as const,
  myOffers: ["jobs", "my-offers"] as const,
  messages: (jobId: string) => ["messages", jobId] as const,
  unreadMessages: ["messages", "unread"] as const,
  jobEligibility: (jobId: string) => ["jobs", "eligibility", jobId] as const,
  jobReviews: (jobId: string) => ["jobs", "reviews", jobId] as const,
  clientReviewsForJob: (jobId: string) => ["jobs", "client-reviews", jobId] as const,
  workerReviews: (workerId: string) => ["workers", "reviews", workerId] as const,
  skills: ["workers", "skills"] as const,
  serviceAreas: ["workers", "service-areas"] as const,
  standing: ["workers", "standing"] as const,
  vetting: ["workers", "vetting"] as const,
  references: ["workers", "references"] as const,
  workPhotos: ["workers", "work-photos"] as const,
  nearbyWorkers: (suburb: string = "", trade: string = "", query: string = "") =>
    ["workers", "directory", suburb, trade, query] as const,
  workerProfile: (workerId: string, suburb: string = "") =>
    ["workers", "profile", workerId, suburb] as const,
  suburbs: ["suburbs"] as const,
  /** Staff-only reads. Never saved to the device (see shouldPersistQuery). */
  adminAnalytics: (days: number) => ["admin", "analytics", days] as const,
  adminUsers: (filters: Record<string, string | number>) => ["admin", "users", filters] as const,
  adminQueue: (name: "documents" | "reviews" | "disputes") => ["admin", "queue", name] as const,
  adminUser: (userId: string) => ["admin", "user", userId] as const,
  mediaUploads: ["media", "uploads-available"] as const,
  /** Screen bundles; under "jobs" so any job change can refresh them too. */
  screens: ["jobs", "screen"] as const,
  workerWorkScreen: ["jobs", "screen", "worker-work"] as const,
  workerHomeScreen: ["jobs", "screen", "worker-home"] as const,
};

/**
 * Mutation keys double as the registry for offline replay: a mutation
 * queued while offline is persisted with its key and re-run on reload
 * using the default mutationFn registered for that key.
 */
export const mutationKeys = {
  createJob: ["createJob"] as const,
  updateJob: ["updateJob"] as const,
  submitOffer: ["submitOffer"] as const,
  bookJob: ["bookJob"] as const,
  submitQuote: ["submitQuote"] as const,
  completeJob: ["completeJob"] as const,
  submitReview: ["submitReview"] as const,
  raiseDispute: ["raiseDispute"] as const,
  respondToDispute: ["respondToDispute"] as const,
  sendMessage: ["sendMessage"] as const,
  registerSkill: ["registerSkill"] as const,
  registerServiceArea: ["registerServiceArea"] as const,
  updateProfile: ["updateProfile"] as const,
  submitIdPhoto: ["submitIdPhoto"] as const,
  submitPoliceClearance: ["submitPoliceClearance"] as const,
  addReference: ["addReference"] as const,
  addWorkPhoto: ["addWorkPhoto"] as const,
  removeWorkPhoto: ["removeWorkPhoto"] as const,
  vouchForWorker: ["vouchForWorker"] as const,
};

/** One place on the vetting card shows how the last step went. */
export interface VettingReport {
  clear: () => void;
  done: (message: string) => void;
  failed: (failure: unknown, fallback: string) => void;
}

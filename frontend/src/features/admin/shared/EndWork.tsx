"use client";

import { useCallback, useState, type FormEvent } from "react";

import { Sheet } from "@/components/ui/Sheet";
import { useDecision } from "@/features/admin/api/queue";

type Props = {
  /** The backend path of the work, e.g. "/ops/jobs/<id>". */
  path: string;
};

/** Ends work under way that can't be finished, for example when one side is frozen. */
export function EndWork({ path }: Props) {
  const [isOpen, setIsOpen] = useState(false);
  // Stable, because the sheet takes focus again whenever it changes.
  const close = useCallback(() => setIsOpen(false), []);
  const end = useDecision(`${path}/close`, close);
  const [note, setNote] = useState("");
  const canSend = note.trim().length >= 3 && !end.isPending;

  function handleSubmit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    if (canSend) end.mutate({ note: note.trim() });
  }

  return (
    <>
      <button type="button" className="btn btn--sm" onClick={() => setIsOpen(true)}>
        End this job
      </button>
      {isOpen && (
        <Sheet title="End this job?" isOpen isFitContent onClose={close}>
          <form className="stack" style={{ gap: 14 }} onSubmit={handleSubmit}>
            <p>
              Use this when the job can&apos;t be finished, for example because one side is frozen.
              The worker or crew can take new work, and no commission is charged. You can&apos;t
              undo it, and nobody is told, so call both people first.
            </p>
            <label className="field">
              <span className="field__label">Why? Only staff see this.</span>
              <textarea
                className="textarea"
                rows={3}
                maxLength={500}
                value={note}
                onChange={(event) => setNote(event.target.value)}
              />
            </label>
            {end.isError && (
              <p className="field-error" role="alert">
                {end.error.message}
              </p>
            )}
            <button type="submit" className="btn btn--primary btn--block" disabled={!canSend}>
              {end.isPending ? "Saving…" : "End job"}
            </button>
          </form>
        </Sheet>
      )}
    </>
  );
}

"use client";

import { useId, useState, type FormEvent } from "react";
import Link from "next/link";

import { BackButton } from "@/components/ui/BackButton";
import { Screen } from "@/components/ui/Screen";
import { Skeleton } from "@/components/ui/States";
import { withNext } from "@/core/session/next-path";
import { useSession } from "@/core/session/SessionProvider";
import { useDeleteAccount } from "@/features/accounts/use-delete-account";

/**
 * Delete your own account (ADR-018). Open to everyone, because Google Play
 * links here; the form appears once signed in. Keep the words in step with the
 * mobile app's `delete_account_page.dart`.
 */
export function DeleteAccountScreen() {
  const { user, isLoading, signOut } = useSession();
  const deletion = useDeleteAccount();
  const [password, setPassword] = useState("");
  const [isDone, setIsDone] = useState(false);
  const passwordId = useId();

  function submit(event: FormEvent): void {
    event.preventDefault();
    if (password === "" || deletion.isPending) return;
    deletion.mutate(password, {
      onSuccess: () => {
        setIsDone(true);
        void signOut("/delete-account");
      },
    });
  }

  return (
    <Screen>
      <div className="topbar">
        <BackButton fallbackHref="/" />
        <h1 className="title">Delete your Maritcho account</h1>
      </div>

      {isDone ? (
        <section className="card stack" role="status">
          <p className="strong">Your account is deleted.</p>
          <Link href="/" className="text-link">
            Go to the start page
          </Link>
        </section>
      ) : (
        <>
          <section className="card stack" style={{ gap: 10, lineHeight: 1.55 }}>
            <p className="strong">This can&apos;t be undone.</p>
            <p className="meta meta--secondary">
              We erase your name, phone number, password, ID and police clearance, photos, messages,
              skills, references and the addresses of your jobs. Jobs you posted that nobody was
              hired for are cancelled.
            </p>
            <p className="meta meta--secondary">
              Finished jobs, reviews and commission records stay, under &ldquo;Former member&rdquo;,
              because they belong to the other person too.
            </p>
            <p className="meta meta--secondary">
              If you have a job that isn&apos;t finished, finish it first.
            </p>
          </section>

          {isLoading && <Skeleton height={48} count={2} />}
          {!isLoading && user === null && (
            <Link
              href={withNext("/signup?mode=login", "/delete-account")}
              className="btn btn--primary btn--cta"
            >
              Log in to delete your account
            </Link>
          )}
          {user !== null && (
            <form className="card stack" onSubmit={submit}>
              <div className="field">
                <label htmlFor={passwordId} className="field__label">
                  Your password for {user.phone}
                </label>
                <input
                  id={passwordId}
                  className="input"
                  type="password"
                  autoComplete="current-password"
                  maxLength={72}
                  value={password}
                  disabled={deletion.isPending}
                  onChange={(event) => setPassword(event.target.value)}
                />
              </div>
              {deletion.error && (
                <p className="field-error" role="alert">
                  {deletion.error.message}
                </p>
              )}
              <button
                type="submit"
                className="btn btn--block"
                style={{ color: "var(--danger)", borderColor: "var(--danger-edge)" }}
                disabled={password === "" || deletion.isPending}
              >
                {deletion.isPending ? "Deleting…" : "Delete my account"}
              </button>
            </form>
          )}
        </>
      )}
    </Screen>
  );
}

"use client";

import { useState } from "react";

import { Icon, type IconName } from "@/components/ui/Icon";
import { PhotoPicker } from "@/components/ui/PhotoPicker";
import { isUploadUnavailable } from "@/core/media/upload";
import { useMediaUploads } from "@/core/media/use-media-uploads";
import { useUpload } from "@/core/media/use-upload";
import type { VettingReport } from "@/features/accounts/account/worker/vetting-report";
import type { DocumentCopy } from "@/features/accounts/vetting-status";

const UNAVAILABLE = "Photo uploads are not available right now. Try again when you have signal.";

type Props = {
  title: string;
  icon: IconName;
  copy: DocumentCopy;
  /** Submits the uploaded photo for review. */
  submit: (url: string) => Promise<unknown>;
  isSubmitting: boolean;
  messages: { sent: string; uploadFailed: string; submitFailed: string };
  report: VettingReport;
};

/** One document the Maritcho team checks (ADR-010): the badge follows their review. */
export function DocumentStep({ title, icon, copy, submit, isSubmitting, messages, report }: Props) {
  const canUpload = useMediaUploads();
  const { upload, isUploading } = useUpload();
  const [isPickerOpen, setIsPickerOpen] = useState(false);
  const isVerified = copy.state === "VERIFIED";

  async function handlePick(files: File[]): Promise<void> {
    const file = files[0];
    if (!file) return;
    report.clear();
    // ADR-005: the tier is earned by a real photo. Never submit a made-up URL.
    if (!canUpload) {
      report.failed(null, UNAVAILABLE);
      return;
    }
    let url: string;
    try {
      url = await upload(file, "photo");
    } catch (failure: unknown) {
      if (isUploadUnavailable(failure)) report.failed(null, UNAVAILABLE);
      else report.failed(failure, messages.uploadFailed);
      return;
    }
    try {
      await submit(url);
      report.done(messages.sent);
    } catch (failure: unknown) {
      report.failed(failure, messages.submitFailed);
    }
  }

  return (
    <div className="card card--compact stack" style={{ gap: 8, background: "var(--bg-subtle)" }}>
      <div className="row row--between">
        <div className="row row--tight">
          <Icon
            name={isVerified ? "shieldCheck" : icon}
            size={16}
            className={isVerified ? "text-emerald" : "text-muted"}
          />
          <span style={{ fontSize: 14, fontWeight: 700 }}>{title}</span>
        </div>
        <span className="meta" role="status">
          {copy.label}
        </span>
      </div>
      <p className="meta meta--secondary" style={{ lineHeight: 1.45 }}>
        {copy.message}
      </p>
      <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
        <button
          type="button"
          className="btn btn--sm btn--soft"
          disabled={isUploading || isSubmitting}
          onClick={() => setIsPickerOpen(true)}
        >
          <Icon name="camera" size={15} />
          {copy.action}
        </button>
      </div>
      <PhotoPicker
        isOpen={isPickerOpen}
        onClose={() => setIsPickerOpen(false)}
        onPick={(files) => void handlePick(files)}
      />
    </div>
  );
}

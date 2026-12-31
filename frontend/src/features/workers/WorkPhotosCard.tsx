"use client";

import { useState } from "react";

import { Icon } from "@/components/ui/Icon";
import { PhotoPicker } from "@/components/ui/PhotoPicker";
import { isUploadUnavailable } from "@/core/media/upload";
import { useUpload } from "@/core/media/use-upload";
import { useAddWorkPhoto, useRemoveWorkPhoto, useWorkPhotos } from "@/features/workers/hooks";
import { MAX_WORK_PHOTOS } from "@/features/workers/work-photos";
import { WorkPhotoGallery } from "@/features/workers/WorkPhotoGallery";

/** "Evidence of works completed" on the worker's account, next to client references. */
export function WorkPhotosCard() {
  const photos = useWorkPhotos();
  const addPhoto = useAddWorkPhoto();
  const removePhoto = useRemoveWorkPhoto();
  const { upload } = useUpload();
  const [isPickerOpen, setIsPickerOpen] = useState(false);
  const [progress, setProgress] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const saved = photos.data ?? [];
  const placesLeft = Math.max(0, MAX_WORK_PHOTOS - saved.length);

  async function handleFiles(files: File[]): Promise<void> {
    const chosen = files.slice(0, placesLeft);
    setError(null);
    setFeedback(null);
    let added = 0;
    try {
      // One at a time: kinder to a weak connection, and each one that lands is kept.
      for (const file of chosen) {
        setProgress(`Uploading ${added + 1} of ${chosen.length}…`);
        await addPhoto.mutateAsync(await upload(file, "photo"));
        added += 1;
      }
      const skipped = files.length - chosen.length;
      setFeedback(
        `${added} photo${added === 1 ? "" : "s"} added.` +
          (skipped > 0 ? ` ${skipped} left out: the most you can show is ${MAX_WORK_PHOTOS}.` : ""),
      );
    } catch (failure: unknown) {
      const reason = isUploadUnavailable(failure)
        ? "Photo uploads are not available right now. Try again when you have signal."
        : failure instanceof Error
          ? failure.message
          : "Could not add the photo.";
      setError(added > 0 ? `${added} of ${chosen.length} photos added. ${reason}` : reason);
    } finally {
      setProgress(null);
    }
  }

  async function handleRemove(index: number): Promise<void> {
    const photo = saved[index];
    if (!photo) return;
    setError(null);
    setFeedback(null);
    try {
      await removePhoto.mutateAsync(photo.id);
    } catch (failure: unknown) {
      setError(failure instanceof Error ? failure.message : "Could not remove the photo.");
    }
  }

  return (
    <section
      className="card card--compact stack"
      style={{ gap: 8, background: "var(--bg-subtle)" }}
      aria-labelledby="work-photos-title"
    >
      <div className="row row--between">
        <div className="row row--tight">
          <Icon
            name={saved.length > 0 ? "check" : "image"}
            size={16}
            className={saved.length > 0 ? "text-emerald" : "text-muted"}
          />
          <h3 id="work-photos-title" style={{ fontSize: 14, fontWeight: 700 }}>
            Evidence of works completed
          </h3>
        </div>
        <span className="meta">
          {saved.length} / {MAX_WORK_PHOTOS} photos
        </span>
      </div>
      <p className="meta meta--secondary" style={{ lineHeight: 1.45 }}>
        Add pictures of work you&apos;ve finished. Clients see them on your profile. We shrink each
        picture for you to save data.
      </p>
      <WorkPhotoGallery
        urls={saved.map((photo) => photo.photo_url)}
        label="Your completed work"
        onRemove={(index) => void handleRemove(index)}
        isRemoving={removePhoto.isPending}
      />
      <button
        type="button"
        className="btn btn--sm btn--soft"
        style={{ alignSelf: "flex-start" }}
        disabled={!photos.isSuccess || placesLeft === 0 || progress !== null}
        onClick={() => setIsPickerOpen(true)}
      >
        <Icon name="camera" size={15} />
        {progress ?? (placesLeft === 0 ? "Remove a photo to add another" : "Add photos")}
      </button>
      {feedback && (
        <p className="meta text-emerald" role="status">
          {feedback}
        </p>
      )}
      {(error ?? photos.error) && (
        <p className="field-error" role="alert">
          {error ?? photos.error?.message}
        </p>
      )}
      <PhotoPicker
        isOpen={isPickerOpen}
        onClose={() => setIsPickerOpen(false)}
        onPick={(files) => void handleFiles(files)}
        multiple={placesLeft > 1}
      />
    </section>
  );
}

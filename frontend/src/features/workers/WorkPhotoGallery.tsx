"use client";

import { useState } from "react";

import { Icon } from "@/components/ui/Icon";
import { mediaSrc } from "@/core/media/upload";

type Props = {
  urls: readonly string[];
  /** What each photo shows, e.g. "Tendai's completed work". */
  label: string;
  /** Adds a remove button to each photo; called with its position. */
  onRemove?: (index: number) => void;
  isRemoving?: boolean;
};

/** Photos cost data, so none download until the person asks to see them. */
export function WorkPhotoGallery({ urls, label, onRemove, isRemoving = false }: Props) {
  const [isShown, setIsShown] = useState(false);
  if (urls.length === 0) return null;

  if (!isShown) {
    return (
      <button type="button" className="btn btn--sm btn--soft" onClick={() => setIsShown(true)}>
        <Icon name="image" size={16} />
        Show {urls.length} photo{urls.length === 1 ? "" : "s"}
      </button>
    );
  }
  return (
    <div className="photo-grid">
      {urls.map((url, index) => {
        const src = mediaSrc(url);
        if (src === null) return null;
        const name = `${label}, photo ${index + 1}`;
        return (
          <div key={url} className="photo-tile photo-tile--square">
            <a href={src} target="_blank" rel="noreferrer">
              {/* eslint-disable-next-line @next/next/no-img-element -- user upload served through the BFF */}
              <img src={src} alt={name} loading="lazy" decoding="async" />
            </a>
            {onRemove && (
              <button
                type="button"
                className="photo-tile__remove"
                aria-label={`Remove photo ${index + 1}`}
                disabled={isRemoving}
                onClick={() => onRemove(index)}
              >
                <Icon name="close" size={16} strokeWidth={2.4} />
              </button>
            )}
          </div>
        );
      })}
    </div>
  );
}

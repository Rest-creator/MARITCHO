"use client";

import { useId, useMemo, useState } from "react";

import { Icon } from "@/components/ui/Icon";
import { matchSuburbs } from "@/core/format/suburbs";
import type { SuburbDraft } from "@/features/accounts/account/use-suburb-draft";

type Props = {
  id: string;
  label: string;
  suburb: SuburbDraft;
  /** The person changed the box: clears the last "saved" message. */
  onEdit: () => void;
  onMessage: (message: string) => void;
};

/** Type a suburb, pick one from the list, or use the phone's location. */
export function SuburbField({ id, label, suburb, onEdit, onMessage }: Props) {
  const listboxId = useId();
  const [isOpen, setIsOpen] = useState(false);
  const normalisedDraft = suburb.draft.trim().toLowerCase();
  const hasExactSuburb = suburb.known !== null;
  const predictedSuburbs = useMemo(
    () => matchSuburbs(suburb.draft, suburb.options).slice(0, 8),
    [suburb.draft, suburb.options],
  );

  function handleLocate(): void {
    onEdit();
    suburb.locate((message) => {
      setIsOpen(false);
      onMessage(message);
    });
  }

  return (
    <div className="field">
      <div className="row row--between row--baseline">
        <label htmlFor={id} className="field__label">
          {label}
        </label>
        <button
          type="button"
          className="text-link row row--tight"
          style={{ fontSize: 13 }}
          disabled={suburb.isLocating}
          onClick={handleLocate}
        >
          <Icon name="pin" size={14} />
          {suburb.isLocating ? "Finding location…" : "Use my location"}
        </button>
      </div>
      <div className="combobox">
        <input
          id={id}
          className="input"
          role="combobox"
          aria-expanded={isOpen}
          aria-controls={listboxId}
          aria-autocomplete="list"
          placeholder="Type or choose your suburb…"
          value={suburb.draft}
          onFocus={() => setIsOpen(true)}
          onBlur={() => setTimeout(() => setIsOpen(false), 150)}
          onChange={(event) => {
            suburb.setDraft(event.target.value);
            setIsOpen(true);
            onEdit();
          }}
        />
        {isOpen && (
          <ul
            id={listboxId}
            role="listbox"
            aria-label="Matching suburbs"
            className="combobox__menu"
          >
            <li role="option" aria-selected={false}>
              <button
                type="button"
                className="combobox__option"
                disabled={suburb.isLocating}
                onMouseDown={(event) => event.preventDefault()}
                onClick={handleLocate}
              >
                <span className="row row--tight">
                  <Icon name="pin" size={16} />
                  <span>
                    {suburb.isLocating
                      ? "Finding your current location…"
                      : "Use my current location"}
                  </span>
                </span>
                <span className="combobox__badge">GPS</span>
              </button>
            </li>
            {predictedSuburbs.map((option) => {
              const isSelected = option.toLowerCase() === normalisedDraft;
              return (
                <li key={option} role="option" aria-selected={isSelected}>
                  <button
                    type="button"
                    className={
                      isSelected ? "combobox__option combobox__option--active" : "combobox__option"
                    }
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => {
                      suburb.setDraft(option);
                      setIsOpen(false);
                      onEdit();
                    }}
                  >
                    <span>{option}</span>
                    {isSelected && <span className="combobox__badge">Selected</span>}
                  </button>
                </li>
              );
            })}
            {suburb.draft.trim() !== "" && !hasExactSuburb ? (
              <li role="option" aria-selected={predictedSuburbs.length === 0}>
                <button
                  type="button"
                  className="combobox__option"
                  onMouseDown={(event) => event.preventDefault()}
                  onClick={() => {
                    suburb.setDraft(suburb.draft.trim());
                    setIsOpen(false);
                    onEdit();
                  }}
                >
                  <span>Use “{suburb.draft.trim()}”</span>
                  <span className="combobox__badge">Write-in</span>
                </button>
              </li>
            ) : (
              <li role="option" aria-selected={false}>
                <button
                  type="button"
                  className="combobox__option"
                  onMouseDown={(event) => event.preventDefault()}
                  onClick={() => {
                    suburb.setDraft("");
                    setIsOpen(true);
                    onEdit();
                  }}
                >
                  <span>Type another suburb…</span>
                  <span className="combobox__badge">Write-in</span>
                </button>
              </li>
            )}
          </ul>
        )}
      </div>
    </div>
  );
}

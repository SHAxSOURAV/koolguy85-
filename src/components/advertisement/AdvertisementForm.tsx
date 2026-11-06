"use client";

import React, { useEffect, useRef, useState } from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { App } from "antd";
import CustomButton from "@/components/common/CustomButton";
import { WarningToaster } from "@/components/toaster";
import { getApiErrorMessage } from "@/utils/apiError";
import { toDateInputValue } from "@/utils/advertisement";
import type { Advertisement } from "@/types/advertisement";

const ACCEPTED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp"];
const MAX_BANNER_BYTES = 5 * 1024 * 1024; // 5 MB

export interface AdvertisementFormValues {
  file: File | null;
  title: string;
  redirectUrl: string;
  startDate: string;
  endDate: string;
}

interface AdvertisementFormProps {
  mode: "create" | "edit";
  heading: string;
  description: string;
  submitLabel: string;
  confirmTitle: string;
  confirmMessage: string;
  /** Existing campaign, for the edit flow. */
  advertisement?: Advertisement;
  isSaving: boolean;
  onSubmit: (values: AdvertisementFormValues) => Promise<unknown>;
}

export default function AdvertisementForm({
  mode,
  heading,
  description,
  submitLabel,
  confirmTitle,
  confirmMessage,
  advertisement,
  isSaving,
  onSubmit,
}: AdvertisementFormProps) {
  const router = useRouter();
  const { message } = App.useApp();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [title, setTitle] = useState("");
  const [redirectUrl, setRedirectUrl] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [toasterOpen, setToasterOpen] = useState(false);

  // Seed from the existing campaign once it arrives.
  useEffect(() => {
    if (!advertisement) return;
    setTitle(advertisement.title ?? "");
    setRedirectUrl(advertisement.redirect_url ?? "");
    setStartDate(toDateInputValue(advertisement.start_date));
    setEndDate(toDateInputValue(advertisement.end_date));
  }, [advertisement]);

  // Object URLs must be released or they leak for the life of the page.
  useEffect(() => {
    return () => {
      if (preview) URL.revokeObjectURL(preview);
    };
  }, [preview]);

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const selected = event.target.files?.[0];
    event.target.value = ""; // allow re-picking the same file after a rejection
    if (!selected) return;

    if (!ACCEPTED_IMAGE_TYPES.includes(selected.type)) {
      setFormError("Please choose a JPG, PNG or WebP image.");
      return;
    }
    if (selected.size > MAX_BANNER_BYTES) {
      setFormError("The banner must be smaller than 5 MB.");
      return;
    }

    setFormError(null);
    setFile(selected);
    if (preview) URL.revokeObjectURL(preview);
    setPreview(URL.createObjectURL(selected));
  };

  const clearPickedFile = () => {
    setFile(null);
    if (preview) URL.revokeObjectURL(preview);
    setPreview(null);
  };

  const handleFormSubmit = (event: React.FormEvent) => {
    event.preventDefault();
    setFormError(null);

    if (mode === "create" && !file) {
      setFormError("A banner image is required.");
      return;
    }
    if (!redirectUrl.trim()) {
      setFormError("The redirect URL is required.");
      return;
    }
    try {
      new URL(redirectUrl.trim());
    } catch {
      setFormError("Please enter a valid URL, including https://");
      return;
    }
    if (!startDate || !endDate) {
      setFormError("Both a start and an end date are required.");
      return;
    }
    if (endDate < startDate) {
      setFormError("The end date cannot be before the start date.");
      return;
    }

    setToasterOpen(true);
  };

  const handleConfirm = async () => {
    setToasterOpen(false);
    try {
      await onSubmit({
        file,
        title: title.trim(),
        redirectUrl: redirectUrl.trim(),
        startDate,
        endDate,
      });
      message.success(
        mode === "create" ? "Advertisement published." : "Advertisement updated."
      );
      router.push("/advertisement");
    } catch (err) {
      setFormError(getApiErrorMessage(err, "Could not save the advertisement."));
    }
  };

  // A freshly picked file wins; otherwise fall back to the stored banner.
  const bannerSrc = preview || advertisement?.banner_url || null;

  return (
    <div className="space-y-6">
      <button
        onClick={() => router.back()}
        className="flex items-center gap-2 text-xl font-bold text-white hover:text-primary-lime transition-colors mb-2"
      >
        <span className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity">
          <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
        </span>
        <span>Advertisement</span>
      </button>

      <form
        onSubmit={handleFormSubmit}
        className="bg-dark-card border border-dark-borderLight rounded-2xl p-6 space-y-6 shadow-none"
      >
        <div>
          <h2 className="text-base font-bold text-white mb-1">{heading}</h2>
          <p className="text-xs text-slate-400">{description}</p>
        </div>

        <div className="space-y-4 text-xs">
          <div>
            <label className="text-slate-300 font-semibold block mb-2">
              Advertisement Banner{mode === "create" ? " *" : ""}
            </label>

            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="w-full h-32 rounded-xl border border-dashed border-dark-borderLight bg-[#021424] hover:border-primary-lime transition-colors flex flex-col items-center justify-center gap-2 cursor-pointer"
            >
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" className="text-slate-400"><rect x="3" y="3" width="18" height="18" rx="2" /><circle cx="8.5" cy="8.5" r="1.5" /><polyline points="21 15 16 10 5 21" /></svg>
              <span className="text-slate-400 text-xs">
                Upload banner image (JPG, PNG, WebP · max 5 MB)
              </span>
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept={ACCEPTED_IMAGE_TYPES.join(",")}
              className="hidden"
              onChange={handleFileChange}
            />

            {bannerSrc && (
              <div className="mt-3 w-40 h-24 rounded-xl border border-dark-borderLight overflow-hidden relative bg-[#021424]">
                {/* Remote S3 banners and blob previews: plain img keeps this
                    independent of next/image remotePatterns config. */}
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={bannerSrc} alt="Banner preview" className="w-full h-full object-cover" />
                {file && (
                  <button
                    type="button"
                    onClick={clearPickedFile}
                    aria-label="Remove selected image"
                    className="absolute top-1 right-1 w-5 h-5 rounded-full bg-red-600 text-white flex items-center justify-center text-xs font-bold hover:scale-110 transition-transform"
                  >
                    ✕
                  </button>
                )}
              </div>
            )}
            {mode === "edit" && !file && (
              <p className="mt-2 text-[11px] text-slate-500">
                Leave this empty to keep the current banner.
              </p>
            )}
          </div>

          <div>
            <label className="text-slate-300 font-semibold block mb-2">Campaign Title</label>
            <input
              type="text"
              placeholder="e.g. Summer Fishing Gear Sale"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white placeholder-slate-500 focus:border-primary-lime outline-none"
            />
          </div>

          <div>
            <label className="text-slate-300 font-semibold block mb-2">
              Advertisement Redirect URL *
            </label>
            <input
              type="url"
              placeholder="e.g https://example.com/summer-sale"
              value={redirectUrl}
              onChange={(e) => setRedirectUrl(e.target.value)}
              className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white placeholder-slate-500 focus:border-primary-lime outline-none"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="text-slate-300 font-semibold block mb-2">Start Date *</label>
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none"
              />
            </div>
            <div>
              <label className="text-slate-300 font-semibold block mb-2">End Date *</label>
              <input
                type="date"
                value={endDate}
                min={startDate || undefined}
                onChange={(e) => setEndDate(e.target.value)}
                className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none"
              />
            </div>
          </div>
        </div>

        {formError && (
          <p className="text-xs text-red-400 bg-red-500/10 border border-red-500/30 rounded-lg px-3 py-2">
            {formError}
          </p>
        )}

        <div className="flex items-center gap-3 pt-2">
          <CustomButton
            title={submitLabel}
            type="submit"
            variant="primary"
            loading={isSaving}
            className="!py-3.5 !px-8 font-bold !rounded-2xl"
          />
          <CustomButton
            title="Cancel"
            onClick={() => router.push("/advertisement")}
            variant="secondary"
            className="!py-3.5 !px-8 font-bold !rounded-2xl"
          />
        </div>
      </form>

      <WarningToaster
        isOpen={toasterOpen}
        onClose={() => setToasterOpen(false)}
        onConfirm={handleConfirm}
        loading={isSaving}
        title={confirmTitle}
        message={confirmMessage}
      />
    </div>
  );
}

"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import Image from "next/image";
import CustomButton from "@/components/common/CustomButton";
import { WarningToaster } from "@/components/toaster";
import { MOCK_ADVERTISEMENTS } from "@/constants/mockData";

export default function EditAdvertisementPage({ params }: { params: { id: string } }) {
  const router = useRouter();
  const ad = MOCK_ADVERTISEMENTS.find((a) => a.id === params.id) || MOCK_ADVERTISEMENTS[0];

  const [redirectUrl, setRedirectUrl] = useState(ad.redirectUrl);
  const [startDate, setStartDate] = useState("2026-07-01");
  const [endDate, setEndDate] = useState("2025-07-13");
  const [previewImage, setPreviewImage] = useState<string | null>(ad.bannerUrl);
  const [toasterOpen, setToasterOpen] = useState(false);

  const handleImageChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setPreviewImage(URL.createObjectURL(e.target.files[0]));
    }
  };

  const handleRemoveImage = (e: React.MouseEvent) => {
    e.stopPropagation();
    setPreviewImage(null);
  };

  const handleFormSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setToasterOpen(true);
  };

  const handleConfirmSave = () => {
    setToasterOpen(false);
    router.push("/advertisement");
  };

  return (
    <div className="space-y-6">
      <button
        onClick={() => router.back()}
        className="flex items-center gap-2 text-xl font-bold text-white hover:text-primary-lime transition-colors mb-2"
      >
        <span className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity">
          <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
        </span>
        <span>Help & support</span>
      </button>

      <form onSubmit={handleFormSubmit} className="bg-dark-card border border-dark-borderLight rounded-2xl p-6 space-y-6 shadow-none">
        <div>
          <h2 className="text-base font-bold text-white mb-1">Update Advertisement</h2>
          <p className="text-xs text-slate-400">
            Modify the advertisement details below. Your changes will be applied immediately or according to the selected schedule.
          </p>
        </div>

        <div className="space-y-4 text-xs">
          <div>
            <label className="text-slate-300 font-semibold block mb-2">Advertisement Banner</label>
            <div className="space-y-3">
              <label className="w-full h-28 rounded-xl border border-dashed border-dark-borderLight bg-[#021424] hover:border-primary-lime transition-colors flex flex-col items-center justify-center gap-2 cursor-pointer relative overflow-hidden">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" className="text-slate-400"><rect x="3" y="3" width="18" height="18" rx="2" /><circle cx="8.5" cy="8.5" r="1.5" /><polyline points="21 15 16 10 5 21" /></svg>
                <span className="text-slate-400 text-xs">Upload banner image (JPG, PNG, WebP)</span>
                <input type="file" accept="image/*" className="hidden" onChange={handleImageChange} />
              </label>

              {previewImage && (
                <div className="w-32 h-20 rounded-xl border border-dark-borderLight overflow-hidden relative group bg-[#021424]">
                  <Image src={previewImage} alt="Banner Thumbnail" fill className="object-cover" />
                  <button
                    type="button"
                    onClick={handleRemoveImage}
                    className="absolute top-1 right-1 w-5 h-5 rounded-full bg-red-600 text-white flex items-center justify-center text-xs font-bold hover:scale-110 transition-transform cursor-pointer"
                  >
                    ✕
                  </button>
                </div>
              )}
            </div>
          </div>

          <div>
            <label className="text-slate-300 font-semibold block mb-2">Advertisement Redirect URL</label>
            <input
              type="url"
              placeholder="e.g https://example.com"
              value={redirectUrl}
              onChange={(e) => setRedirectUrl(e.target.value)}
              className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white placeholder-slate-500 focus:border-primary-lime outline-none"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="text-slate-300 font-semibold block mb-2">Start Date</label>
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white placeholder-slate-500 focus:border-primary-lime outline-none"
              />
            </div>
            <div>
              <label className="text-slate-300 font-semibold block mb-2">End Date</label>
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white placeholder-slate-500 focus:border-primary-lime outline-none"
              />
            </div>
          </div>
        </div>

        <div className="pt-2">
          <CustomButton title="Save The Changes" type="submit" variant="primary" className="!py-3.5 !px-8 font-bold !rounded-2xl" />
        </div>
      </form>

      <WarningToaster
        isOpen={toasterOpen}
        onClose={() => setToasterOpen(false)}
        onConfirm={handleConfirmSave}
        title="Update Advertisement !"
        message="Are you sure you want to save the changes to this advertisement? The updated information will be reflected immediately or according to the scheduled dates."
      />
    </div>
  );
}

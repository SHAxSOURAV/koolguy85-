"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import Image from "next/image";
import CustomButton from "@/components/common/CustomButton";
import { WarningToaster } from "@/components/toaster";

export default function CreateAdvertisementPage() {
  const router = useRouter();
  const [redirectUrl, setRedirectUrl] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [previewImage, setPreviewImage] = useState<string | null>(null);
  const [toasterOpen, setToasterOpen] = useState(false);

  const handleImageChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setPreviewImage(URL.createObjectURL(e.target.files[0]));
    }
  };

  const handleFormSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setToasterOpen(true);
  };

  const handleConfirmPublish = () => {
    setToasterOpen(false);
    router.push("/advertisement");
  };

  return (
    <div className="space-y-6 max-w-4xl">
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
          <h2 className="text-base font-bold text-white mb-1">Create New Advertisement</h2>
          <p className="text-xs text-slate-400">
            Fill in the advertisement details below to create a new campaign and schedule when it will appear in the application.
          </p>
        </div>

        <div className="space-y-4 text-xs">
          <div>
            <label className="text-slate-300 font-semibold block mb-2">Advertisement Banner</label>
            <label className="w-full h-32 rounded-xl border border-dashed border-dark-borderLight bg-[#021424] hover:border-primary-lime transition-colors flex flex-col items-center justify-center gap-2 cursor-pointer relative overflow-hidden">
              {previewImage ? (
                <Image src={previewImage} alt="Banner Preview" fill className="object-cover" />
              ) : (
                <>
                  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" className="text-slate-400"><rect x="3" y="3" width="18" height="18" rx="2" /><circle cx="8.5" cy="8.5" r="1.5" /><polyline points="21 15 16 10 5 21" /></svg>
                  <span className="text-slate-400 text-xs">Upload banner image (JPG, PNG, WebP)</span>
                </>
              )}
              <input type="file" accept="image/*" className="hidden" onChange={handleImageChange} />
            </label>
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
          <CustomButton title="Publish" type="submit" variant="primary" className="!py-3.5 !px-8 font-bold !rounded-2xl" />
        </div>
      </form>

      <WarningToaster
        isOpen={toasterOpen}
        onClose={() => setToasterOpen(false)}
        onConfirm={handleConfirmPublish}
        title="Publish Advertisement !"
        message="Are you sure you want to publish this advertisement? It will become visible according to the selected schedule."
      />
    </div>
  );
}

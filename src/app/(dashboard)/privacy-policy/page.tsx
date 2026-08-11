"use client";

import React, { useState } from "react";
import CustomButton from "@/components/common/CustomButton";
import Image from "next/image";
import RichTextEditor from "@/components/common/RichTextEditor";
import { WarningToaster } from "@/components/toaster";
import { useRouter } from "next/navigation";

export default function PrivacyPolicyPage() {
  const [content, setContent] = useState(
    "Your privacy is extremely important to us. This privacy policy explains how Koolguy85 / Reel Circle collects, uses, protects, and discloses personal information obtained from users of our platform..."
  );
  const [toasterOpen, setToasterOpen] = useState(false);
  const router = useRouter();

  const handleConfirmSave = () => {
    // Implement save logic here
    setToasterOpen(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <h1 className="text-xl font-bold text-white flex items-center gap-2">
          <span onClick={() => router.back()} className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity"><Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" /></span> Privacy Policy
        </h1>
        <CustomButton title="Save changes" onClick={() => setToasterOpen(true)} variant="primary" />
      </div>

      <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-6 shadow-none space-y-4">
        <h3 className="text-lg font-bold text-white mb-4">Privacy & Data Policy</h3>
        <RichTextEditor value={content} onChange={setContent} />
      </div>

      <WarningToaster
        isOpen={toasterOpen}
        onClose={() => setToasterOpen(false)}
        onConfirm={handleConfirmSave}
        title="Update Privacy Policy !"
        message="Are you sure you want to update the Privacy Policy? These changes will apply immediately to all users."
      />
    </div>
  );
}

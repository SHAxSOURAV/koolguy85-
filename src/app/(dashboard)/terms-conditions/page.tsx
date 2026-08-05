"use client";

import React, { useState } from "react";
import PageHeader from "@/components/common/PageHeader";
import CustomButton from "@/components/common/CustomButton";
import Image from "next/image";
import RichTextEditor from "@/components/common/RichTextEditor";
import { WarningToaster } from "@/components/toaster";

export default function TermsConditionsPage() {
  const [content, setContent] = useState(
    "Welcome to Koolguy85 / Reel Circle Fishing Platform. By accessing or using our website, services, and mobile applications, you agree to comply with and be bound by the following terms and conditions..."
  );
  const [toasterOpen, setToasterOpen] = useState(false);

  const handleConfirmSave = () => {
    // Implement save logic here
    setToasterOpen(false);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Terms & Conditions"
        description="Manage system terms of service and legal agreement guidelines"
        icon={<Image src="/terms-condition.svg" alt="Terms" width={20} height={20} className="w-5 h-5" />}
        action={<CustomButton title="Save Changes" variant="primary" onClick={() => setToasterOpen(true)} />}
      />

      <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-6 shadow-none space-y-4">
        <h3 className="text-lg font-bold text-white mb-4">Platform Terms & Conditions</h3>
        <RichTextEditor value={content} onChange={setContent} />
      </div>

      <WarningToaster
        isOpen={toasterOpen}
        onClose={() => setToasterOpen(false)}
        onConfirm={handleConfirmSave}
        title="Update Terms & Conditions !"
        message="Are you sure you want to update the Terms & Conditions? These changes will apply immediately to all users."
      />
    </div>
  );
}

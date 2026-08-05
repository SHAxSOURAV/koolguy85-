"use client";

import React, { useState } from "react";
import PageHeader from "@/components/common/PageHeader";
import CustomButton from "@/components/common/CustomButton";
import Image from "next/image";
import RichTextEditor from "@/components/common/RichTextEditor";
import { WarningToaster } from "@/components/toaster";

export default function PrivacyPolicyPage() {
  const [content, setContent] = useState(
    "Your privacy is extremely important to us. This privacy policy explains how Koolguy85 / Reel Circle collects, uses, protects, and discloses personal information obtained from users of our platform..."
  );
  const [toasterOpen, setToasterOpen] = useState(false);

  const handleConfirmSave = () => {
    // Implement save logic here
    setToasterOpen(false);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Privacy Policy"
        description="Update user data privacy policies, disclosures and GDPR compliance"
        icon={<Image src="/privacy-policy.svg" alt="Privacy" width={20} height={20} className="w-5 h-5" />}
        action={<CustomButton title="Save Changes" variant="primary" onClick={() => setToasterOpen(true)} />}
      />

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

"use client";

import React, { useEffect, useState } from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { App } from "antd";
import CustomButton from "@/components/common/CustomButton";
import { ErrorState, SkeletonBlock } from "@/components/common/QueryStateView";
import { WarningToaster } from "@/components/toaster";
import {
  useGetLegalCompanyInfoQuery,
  useUpdateLegalCompanyInfoMutation,
} from "@/redux/features/cms/cmsApi";
import { getApiErrorMessage } from "@/utils/apiError";
import type { LegalCompanyInfo } from "@/types/cms";

const EMPTY_INFO: LegalCompanyInfo = {
  company_name: "",
  business_type: "",
  registered_address: "",
  jurisdiction: "",
  contact_email: "",
  official_website: "",
};

/** Field order drives both the read view and the edit form. */
const FIELDS: ReadonlyArray<{
  key: keyof LegalCompanyInfo;
  label: string;
  type?: React.HTMLInputTypeAttribute;
}> = [
  { key: "company_name", label: "Company Name" },
  { key: "business_type", label: "Business Type" },
  { key: "registered_address", label: "Registered Address" },
  { key: "jurisdiction", label: "Jurisdiction" },
  { key: "contact_email", label: "Contact Email", type: "email" },
  { key: "official_website", label: "Official Website", type: "url" },
];

export default function LegalInfoPage() {
  const router = useRouter();
  const { message } = App.useApp();

  const [isEditing, setIsEditing] = useState(false);
  const [toasterOpen, setToasterOpen] = useState(false);
  const [form, setForm] = useState<LegalCompanyInfo>(EMPTY_INFO);
  const [saveError, setSaveError] = useState<string | null>(null);

  const { data, isLoading, isError, error, refetch } = useGetLegalCompanyInfoQuery();
  const [updateInfo, { isLoading: isSaving }] = useUpdateLegalCompanyInfoMutation();

  useEffect(() => {
    if (data) setForm({ ...EMPTY_INFO, ...data });
  }, [data]);

  const setField = (key: keyof LegalCompanyInfo, value: string) =>
    setForm((prev) => ({ ...prev, [key]: value }));

  const handleOpenConfirm = () => {
    setSaveError(null);
    if (!form.company_name.trim()) {
      setSaveError("Company name cannot be empty.");
      return;
    }
    if (form.contact_email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.contact_email.trim())) {
      setSaveError("Please enter a valid contact email address.");
      return;
    }
    setToasterOpen(true);
  };

  const handleConfirmSave = async () => {
    setToasterOpen(false);
    try {
      await updateInfo({
        company_name: form.company_name.trim(),
        business_type: form.business_type.trim(),
        registered_address: form.registered_address.trim(),
        jurisdiction: form.jurisdiction.trim(),
        contact_email: form.contact_email.trim(),
        official_website: form.official_website.trim(),
      }).unwrap();
      message.success("Legal & company info updated.");
      setIsEditing(false);
    } catch (err) {
      setSaveError(getApiErrorMessage(err, "Could not update the company information."));
    }
  };

  const header = (
    <h1 className="text-xl font-bold text-white flex items-center gap-2 mb-6">
      <span
        className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity"
        onClick={() => router.back()}
      >
        <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
      </span>
      Legal &amp; Company Info
    </h1>
  );

  if (isLoading) {
    return (
      <div className="space-y-6">
        {header}
        <SkeletonBlock className="h-72 !rounded-2xl" />
      </div>
    );
  }

  if (isError) {
    return (
      <div className="space-y-6">
        {header}
        <ErrorState
          message={getApiErrorMessage(error, "Could not load the company information.")}
          onRetry={refetch}
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {header}

      {!isEditing ? (
        <>
          <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
            <div className="px-6 py-4 border-b border-dark-borderLight bg-[#021424]">
              <h3 className="text-lg font-bold text-white italic">Legal &amp; Company Info</h3>
            </div>
            <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-8 text-sm">
              {FIELDS.map((field) => (
                <div key={field.key}>
                  <span className="text-xs text-slate-400 block mb-1 italic">{field.label}</span>
                  <span className="font-semibold text-white break-words">
                    {form[field.key] || "—"}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <CustomButton
            title="Edit Information"
            variant="primary"
            onClick={() => {
              setSaveError(null);
              setIsEditing(true);
            }}
            icon={<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M17 3a2.828 2.828 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5L17 3z"></path></svg>}
          />
        </>
      ) : (
        <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
          <div className="px-6 py-4 border-b border-dark-borderLight bg-[#021424]">
            <h3 className="text-lg font-bold text-white">Update Legal &amp; Company Info</h3>
            <p className="text-xs text-slate-400">Manage and update your official company details.</p>
          </div>
          <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-6 text-sm">
            {FIELDS.map((field) => (
              <div key={field.key}>
                <label className="text-slate-300 font-semibold block mb-2">{field.label}</label>
                <input
                  type={field.type ?? "text"}
                  value={form[field.key]}
                  onChange={(e) => setField(field.key, e.target.value)}
                  className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none"
                />
              </div>
            ))}

            {saveError && (
              <p className="md:col-span-2 text-xs text-red-400 bg-red-500/10 border border-red-500/30 rounded-lg px-3 py-2">
                {saveError}
              </p>
            )}

            <div className="md:col-span-2 flex items-center gap-3 pt-2">
              <CustomButton
                title="Save The Changes"
                variant="primary"
                onClick={handleOpenConfirm}
                loading={isSaving}
                className="!w-auto !inline-flex !text-white"
              />
              <CustomButton
                title="Cancel"
                variant="secondary"
                onClick={() => {
                  setForm({ ...EMPTY_INFO, ...(data ?? {}) });
                  setSaveError(null);
                  setIsEditing(false);
                }}
                className="!w-auto !inline-flex"
              />
            </div>
          </div>
        </div>
      )}

      <WarningToaster
        isOpen={toasterOpen}
        onClose={() => setToasterOpen(false)}
        onConfirm={handleConfirmSave}
        loading={isSaving}
        title="Update Legal Info !"
        message="Are you sure you want to update the legal & company information? These changes will be reflected across the platform."
      />
    </div>
  );
}

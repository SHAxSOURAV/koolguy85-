"use client";

import React, { useState } from "react";
import PageHeader from "@/components/common/PageHeader";
import CustomButton from "@/components/common/CustomButton";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { WarningToaster } from "@/components/toaster";

export default function LegalInfoPage() {
  const router = useRouter();
  const [isEditing, setIsEditing] = useState(false);
  const [toasterOpen, setToasterOpen] = useState(false);

  const [companyName, setCompanyName] = useState("SnowOut Inc.");
  const [businessType, setBusinessType] = useState("Mobile & Web Application");
  const [registeredAddress, setRegisteredAddress] = useState("221B Maple Street, New York, NY 10001");
  const [jurisdiction, setJurisdiction] = useState("United States");
  const [contactEmail, setContactEmail] = useState("support@snowout.com");
  const [websiteUrl, setWebsiteUrl] = useState("http://www.snowout.com");

  const handleConfirmSave = () => {
    setToasterOpen(false);
    setIsEditing(false);
  };

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-bold text-white flex items-center gap-2 mb-6">
        <span 
          className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity" 
          onClick={() => router.back()}
        >
          <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
        </span>
        Legal & Company Info
      </h1>

      {!isEditing ? (
        <>
          <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
            <div className="px-6 py-4 border-b border-dark-borderLight bg-[#021424]">
              <h3 className="text-lg font-bold text-white italic">Legal & Company Info</h3>
            </div>
            <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-8 text-sm">
              <div>
                <span className="text-xs text-slate-400 block mb-1 italic">Company Name</span>
                <span className="font-semibold text-white">{companyName}</span>
              </div>
              <div>
                <span className="text-xs text-slate-400 block mb-1 italic">Business Type</span>
                <span className="font-semibold text-white">{businessType}</span>
              </div>
              <div>
                <span className="text-xs text-slate-400 block mb-1 italic">Registered Address</span>
                <span className="font-semibold text-white">{registeredAddress}</span>
              </div>
              <div>
                <span className="text-xs text-slate-400 block mb-1 italic">Contact Email</span>
                <span className="font-semibold text-white">{contactEmail}</span>
              </div>
              <div>
                <span className="text-xs text-slate-400 block mb-1 italic">Jurisdiction</span>
                <span className="font-semibold text-white">{jurisdiction}</span>
              </div>
              <div>
                <span className="text-xs text-slate-400 block mb-1 italic">Official Website</span>
                <span className="font-semibold text-white">{websiteUrl}</span>
              </div>
            </div>
          </div>
          
          <CustomButton 
            title="Save Changes" 
            variant="primary" 
            onClick={() => setIsEditing(true)}
            icon={<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M17 3a2.828 2.828 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5L17 3z"></path></svg>}
          />
        </>
      ) : (
        <>
          <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
            <div className="px-6 py-4 border-b border-dark-borderLight bg-[#021424]">
              <h3 className="text-lg font-bold text-white">Update Legal & Company Info</h3>
              <p className="text-xs text-slate-400">Manage and update your official company details.</p>
            </div>
            <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-6 text-sm">
              <div>
                <label className="text-slate-300 font-semibold block mb-2">Company Name</label>
                <input
                  type="text"
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                  className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none"
                />
              </div>
              <div>
                <label className="text-slate-300 font-semibold block mb-2">Business Type</label>
                <input
                  type="text"
                  value={businessType}
                  onChange={(e) => setBusinessType(e.target.value)}
                  className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none"
                />
              </div>
              <div>
                <label className="text-slate-300 font-semibold block mb-2">Registered Address</label>
                <input
                  type="text"
                  value={registeredAddress}
                  onChange={(e) => setRegisteredAddress(e.target.value)}
                  className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none"
                />
              </div>
              <div>
                <label className="text-slate-300 font-semibold block mb-2">Jurisdiction</label>
                <input
                  type="text"
                  value={jurisdiction}
                  onChange={(e) => setJurisdiction(e.target.value)}
                  className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none"
                />
              </div>
              <div>
                <label className="text-slate-300 font-semibold block mb-2">Contact Email</label>
                <input
                  type="email"
                  value={contactEmail}
                  onChange={(e) => setContactEmail(e.target.value)}
                  className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none"
                />
              </div>
              <div>
                <label className="text-slate-300 font-semibold block mb-2">Website URL</label>
                <input
                  type="url"
                  value={websiteUrl}
                  onChange={(e) => setWebsiteUrl(e.target.value)}
                  className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none"
                />
              </div>
              
              <div className="md:col-span-2 pt-2">
                <CustomButton 
                  title="Save The Changes" 
                  variant="primary" 
                  onClick={() => setToasterOpen(true)}
                  className="!w-auto !inline-flex !text-white"
                />
              </div>
            </div>
          </div>
        </>
      )}

      <WarningToaster
        isOpen={toasterOpen}
        onClose={() => setToasterOpen(false)}
        onConfirm={handleConfirmSave}
        title="Update Legal Info !"
        message="Are you sure you want to update the legal & company information? These changes will be reflected across the platform."
      />
    </div>
  );
}

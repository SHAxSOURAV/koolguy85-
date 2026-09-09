"use client";

import React, { useState } from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import CustomButton from "@/components/common/CustomButton";
import { WarningToaster } from "@/components/toaster";
import UserAvatar from "@/components/common/UserAvatar";

type ViewState = "main" | "edit-profile" | "edit-password";

export default function ProfilePage() {
  const router = useRouter();
  const [view, setView] = useState<ViewState>("main");
  
  const [profileToasterOpen, setProfileToasterOpen] = useState(false);
  const [passwordToasterOpen, setPasswordToasterOpen] = useState(false);

  const [showOldPassword, setShowOldPassword] = useState(false);
  const [showNewPassword, setShowNewPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const [fullName, setFullName] = useState("Roberts Junior");
  const [contactPhone, setContactPhone] = useState("+1 919-555-0284");

  const handleConfirmProfileSave = () => {
    setProfileToasterOpen(false);
    setView("main");
  };

  const handleConfirmPasswordSave = () => {
    setPasswordToasterOpen(false);
    setView("main");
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
        Manage Profile
      </h1>

      {view === "main" && (
        <>
          <div className="w-24 h-24 rounded-3xl overflow-hidden bg-[#021424] border border-dark-borderLight relative mb-6">
            <UserAvatar name={fullName} size="xl" className="w-full h-full rounded-none" />
          </div>

          <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
            <div className="px-6 py-4 border-b border-dark-borderLight bg-[#021424]">
              <h3 className="text-lg font-bold text-white italic">My Information</h3>
            </div>
            <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-8 text-sm">
              <div>
                <span className="text-xs text-slate-400 block mb-1 italic">Full Name</span>
                <span className="font-semibold text-white">{fullName}</span>
              </div>
              <div>
                <span className="text-xs text-slate-400 block mb-1 italic">Email Address</span>
                <span className="font-semibold text-white">robert@canaletto.com</span>
              </div>
              <div>
                <span className="text-xs text-slate-400 block mb-1 italic">Contact Phone / WhatsApp</span>
                <span className="font-semibold text-white">{contactPhone}</span>
              </div>
            </div>
          </div>

          <div className="flex gap-4">
            <div 
              onClick={() => setView("edit-profile")}
              className="flex items-center cursor-pointer gap-2 px-6 py-3 bg-gradient-to-r from-[#74bf22] to-[#009ce3] text-white font-bold rounded-xl hover:opacity-90 transition-colors"
            >
              <Image src="/update-profile.svg" alt="Edit Profile" width={16} height={16} className="w-4 h-4" />
              Update profile
            </div>
            <div 
              onClick={() => setView("edit-password")}
              className="flex items-center cursor-pointer gap-2 px-6 py-3 bg-[#ef4444] text-white font-bold rounded-xl hover:bg-[#ef4444]/90 transition-colors"
            >
              <Image src="/update-pass.svg" alt="Edit Password" width={16} height={16} className="w-4 h-4" />
              Update password
            </div>
          </div>
        </>
      )}

      {view === "edit-profile" && (
        <>
          <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
            <div className="px-6 py-4 border-b border-dark-borderLight bg-[#021424]">
              <h3 className="text-lg font-bold text-white">Update profile</h3>
              <p className="text-xs text-slate-400">Review and update your details as needed</p>
            </div>
            
            <div className="p-6 space-y-6">
              <div className="w-20 h-20 rounded-2xl overflow-hidden bg-[#021424] border border-dark-borderLight relative">
                <UserAvatar name={fullName} size="xl" className="w-full h-full rounded-none" />
                <div className="absolute bottom-1 right-1 w-6 h-6 bg-primary-lime rounded-full flex items-center justify-center border border-dark-card cursor-pointer">
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#020d18" strokeWidth="2"><path d="M17 3a2.828 2.828 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5L17 3z"></path></svg>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <label className="text-slate-300 font-semibold block mb-2">Full Name</label>
                  <input
                    type="text"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    className="w-full h-11 px-4 rounded-xl text-sm bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none"
                  />
                </div>
                <div>
                  <label className="text-slate-300 font-semibold block mb-2">Contact Phone / WhatsApp</label>
                  <input
                    type="text"
                    value={contactPhone}
                    onChange={(e) => setContactPhone(e.target.value)}
                    className="w-full h-11 px-4 rounded-xl text-sm bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none"
                  />
                </div>
              </div>

              <div className="flex gap-2 items-start text-xs text-red-500">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="mt-0.5 shrink-0"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect><line x1="9" y1="9" x2="15" y2="15"></line><line x1="15" y1="9" x2="9" y2="15"></line></svg>
                <span>Email updates are restricted for tier admin (Tier 0) users, as the email address is directly linked to authentication, security verification, and system records.</span>
              </div>

              <div className="pt-2">
                <CustomButton 
                  title="Save The Changes" 
                  variant="primary" 
                  onClick={() => setProfileToasterOpen(true)}
                  className="!w-auto !inline-flex !text-white"
                />
              </div>
            </div>
          </div>
        </>
      )}

      {view === "edit-password" && (
        <>
          <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
            <div className="px-6 py-4 border-b border-dark-borderLight bg-[#021424]">
              <h3 className="text-lg font-bold text-white">Update Password</h3>
              <p className="text-xs text-slate-400">Change your password to keep your account secure.</p>
            </div>
            
            <div className="p-6 space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="relative">
                  <label className="text-slate-300 font-semibold block mb-2 text-xs">Old password</label>
                  <input
                    type={showOldPassword ? "text" : "password"}
                    placeholder="********"
                    className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none pr-12 text-sm"
                  />
                  <button 
                    type="button"
                    onClick={() => setShowOldPassword(!showOldPassword)}
                    className="absolute right-4 top-8 text-slate-400 hover:text-white z-10 cursor-pointer p-1"
                  >
                    {showOldPassword ? (
                      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle></svg>
                    ) : (
                      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path><line x1="1" y1="1" x2="23" y2="23"></line></svg>
                    )}
                  </button>
                </div>
                <div className="relative">
                  <label className="text-slate-300 font-semibold block mb-2 text-xs">New password</label>
                  <input
                    type={showNewPassword ? "text" : "password"}
                    placeholder="********"
                    className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none pr-12 text-sm"
                  />
                  <button 
                    type="button"
                    onClick={() => setShowNewPassword(!showNewPassword)}
                    className="absolute right-4 top-8 text-slate-400 hover:text-white z-10 cursor-pointer p-1"
                  >
                    {showNewPassword ? (
                      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle></svg>
                    ) : (
                      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path><line x1="1" y1="1" x2="23" y2="23"></line></svg>
                    )}
                  </button>
                </div>
                <div className="relative md:col-span-2">
                  <label className="text-slate-300 font-semibold block mb-2 text-xs">Confirm new password</label>
                  <input
                    type={showConfirmPassword ? "text" : "password"}
                    placeholder="********"
                    className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none pr-12 text-sm"
                  />
                  <button 
                    type="button"
                    onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                    className="absolute right-4 top-8 text-slate-400 hover:text-white z-10 cursor-pointer p-1"
                  >
                    {showConfirmPassword ? (
                      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle></svg>
                    ) : (
                      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path><line x1="1" y1="1" x2="23" y2="23"></line></svg>
                    )}
                  </button>
                </div>
              </div>

              <div className="pt-2">
                <CustomButton 
                  title="Save The Changes" 
                  variant="primary" 
                  onClick={() => setPasswordToasterOpen(true)}
                  className="!w-auto !inline-flex !text-white"
                />
              </div>
            </div>
          </div>
        </>
      )}

      <WarningToaster
        isOpen={profileToasterOpen}
        onClose={() => setProfileToasterOpen(false)}
        onConfirm={handleConfirmProfileSave}
        title="Save Profile Changes !"
        message="Are you sure you want to update your profile information? Your changes will be applied immediately."
      />
      <WarningToaster
        isOpen={passwordToasterOpen}
        onClose={() => setPasswordToasterOpen(false)}
        onConfirm={handleConfirmPasswordSave}
        title="Change Password !"
        message="Are you sure you want to update your password? You will need to use the new password the next time you log in."
      />
    </div>
  );
}

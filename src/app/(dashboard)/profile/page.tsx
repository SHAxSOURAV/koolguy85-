"use client";

import React, { useEffect, useRef, useState } from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { App } from "antd";
import CustomButton from "@/components/common/CustomButton";
import UserAvatar from "@/components/common/UserAvatar";
import { ErrorState, SkeletonBlock } from "@/components/common/QueryStateView";
import { WarningToaster } from "@/components/toaster";
import {
  useGetAdminProfileQuery,
  useUpdateAdminPasswordMutation,
  useUpdateAdminProfileMutation,
} from "@/redux/features/profile/profileApi";
import { getApiErrorMessage } from "@/utils/apiError";

type ViewState = "main" | "edit-profile" | "edit-password";

const ACCEPTED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp"];
const MAX_AVATAR_BYTES = 5 * 1024 * 1024; // 5 MB

const EyeToggle = ({ shown, onToggle }: { shown: boolean; onToggle: () => void }) => (
  <button
    type="button"
    onClick={onToggle}
    aria-label={shown ? "Hide password" : "Show password"}
    className="absolute right-4 top-8 text-slate-400 hover:text-white z-10 cursor-pointer p-1"
  >
    {shown ? (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle></svg>
    ) : (
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path><line x1="1" y1="1" x2="23" y2="23"></line></svg>
    )}
  </button>
);

export default function ProfilePage() {
  const router = useRouter();
  const { message } = App.useApp();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [view, setView] = useState<ViewState>("main");
  const [profileToasterOpen, setProfileToasterOpen] = useState(false);
  const [passwordToasterOpen, setPasswordToasterOpen] = useState(false);

  const [showOldPassword, setShowOldPassword] = useState(false);
  const [showNewPassword, setShowNewPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const [fullName, setFullName] = useState("");
  const [contactPhone, setContactPhone] = useState("");
  const [avatarFile, setAvatarFile] = useState<File | null>(null);
  const [avatarPreview, setAvatarPreview] = useState<string | null>(null);
  const [profileError, setProfileError] = useState<string | null>(null);

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [passwordError, setPasswordError] = useState<string | null>(null);

  const { data: profile, isLoading, isError, error, refetch } = useGetAdminProfileQuery();
  const [updateProfile, { isLoading: isSavingProfile }] = useUpdateAdminProfileMutation();
  const [updatePassword, { isLoading: isSavingPassword }] = useUpdateAdminPasswordMutation();

  // Seed the editable fields once the profile arrives (and after any refetch).
  useEffect(() => {
    if (!profile) return;
    setFullName(profile.full_name ?? "");
    setContactPhone(profile.phone_number ?? "");
  }, [profile]);

  // Object URLs are a leak if we don't hand them back.
  useEffect(() => {
    return () => {
      if (avatarPreview) URL.revokeObjectURL(avatarPreview);
    };
  }, [avatarPreview]);

  const resetProfileEdits = () => {
    setFullName(profile?.full_name ?? "");
    setContactPhone(profile?.phone_number ?? "");
    setAvatarFile(null);
    if (avatarPreview) URL.revokeObjectURL(avatarPreview);
    setAvatarPreview(null);
    setProfileError(null);
  };

  const handleAvatarPick = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    // Let the same file be re-picked after a rejection.
    event.target.value = "";
    if (!file) return;

    if (!ACCEPTED_IMAGE_TYPES.includes(file.type)) {
      setProfileError("Please choose a JPG, PNG or WebP image.");
      return;
    }
    if (file.size > MAX_AVATAR_BYTES) {
      setProfileError("The image must be smaller than 5 MB.");
      return;
    }

    setProfileError(null);
    setAvatarFile(file);
    if (avatarPreview) URL.revokeObjectURL(avatarPreview);
    setAvatarPreview(URL.createObjectURL(file));
  };

  const openProfileToaster = () => {
    setProfileError(null);
    if (!fullName.trim()) {
      setProfileError("Full name cannot be empty.");
      return;
    }
    setProfileToasterOpen(true);
  };

  const handleConfirmProfileSave = async () => {
    setProfileToasterOpen(false);
    try {
      await updateProfile({
        full_name: fullName.trim(),
        phone_number: contactPhone.trim(),
        file: avatarFile,
      }).unwrap();

      setAvatarFile(null);
      if (avatarPreview) URL.revokeObjectURL(avatarPreview);
      setAvatarPreview(null);
      message.success("Profile updated successfully.");
      setView("main");
    } catch (err) {
      setProfileError(getApiErrorMessage(err, "Could not update your profile."));
    }
  };

  const openPasswordToaster = () => {
    setPasswordError(null);
    if (!currentPassword || !newPassword || !confirmPassword) {
      setPasswordError("Please fill in all three password fields.");
      return;
    }
    if (newPassword.length < 8) {
      setPasswordError("The new password must be at least 8 characters.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setPasswordError("New password and confirmation do not match.");
      return;
    }
    setPasswordToasterOpen(true);
  };

  const handleConfirmPasswordSave = async () => {
    setPasswordToasterOpen(false);
    try {
      const res = await updatePassword({
        current_password: currentPassword,
        new_password: newPassword,
        confirm_password: confirmPassword,
      }).unwrap();

      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      message.success(res?.message || "Password updated successfully.");
      setView("main");
    } catch (err) {
      setPasswordError(getApiErrorMessage(err, "Could not change your password."));
    }
  };

  const pageTitle = (
    <h1 className="text-xl font-bold text-white flex items-center gap-2 mb-6">
      <span
        className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity"
        onClick={() => router.back()}
      >
        <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
      </span>
      Manage Profile
    </h1>
  );

  if (isLoading) {
    return (
      <div className="space-y-6">
        {pageTitle}
        <SkeletonBlock className="h-24 w-24 !rounded-3xl" />
        <SkeletonBlock className="h-52 !rounded-2xl" />
        <SkeletonBlock className="h-12 w-80 !rounded-xl" />
      </div>
    );
  }

  if (isError || !profile) {
    return (
      <div className="space-y-6">
        {pageTitle}
        <ErrorState
          message={getApiErrorMessage(error, "Could not load your profile.")}
          onRetry={refetch}
        />
      </div>
    );
  }

  const displayName = profile.full_name?.trim() || profile.email.split("@")[0];
  const avatarSrc = avatarPreview || profile.profile_picture || undefined;

  return (
    <div className="space-y-6">
      {pageTitle}

      {view === "main" && (
        <>
          <div className="w-24 h-24 rounded-3xl overflow-hidden bg-[#021424] border border-dark-borderLight relative mb-6">
            <UserAvatar
              name={displayName}
              size="xl"
              src={profile.profile_picture || undefined}
              initials={profile.initials}
              className="w-full h-full rounded-none"
            />
          </div>

          <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
            <div className="px-6 py-4 border-b border-dark-borderLight bg-[#021424]">
              <h3 className="text-lg font-bold text-white italic">My Information</h3>
            </div>
            <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-8 text-sm">
              <div>
                <span className="text-xs text-slate-400 block mb-1 italic">Full Name</span>
                <span className="font-semibold text-white">{displayName}</span>
              </div>
              <div>
                <span className="text-xs text-slate-400 block mb-1 italic">Email Address</span>
                <span className="font-semibold text-white">{profile.email}</span>
              </div>
              <div>
                <span className="text-xs text-slate-400 block mb-1 italic">Contact Phone / WhatsApp</span>
                <span className="font-semibold text-white">{profile.phone_number || "—"}</span>
              </div>
              {profile.username && (
                <div>
                  <span className="text-xs text-slate-400 block mb-1 italic">Username</span>
                  <span className="font-semibold text-white">{profile.username}</span>
                </div>
              )}
            </div>
          </div>

          <div className="flex gap-4">
            <div
              onClick={() => {
                resetProfileEdits();
                setView("edit-profile");
              }}
              className="flex items-center cursor-pointer gap-2 px-6 py-3 bg-gradient-to-r from-[#74bf22] to-[#009ce3] text-white font-bold rounded-xl hover:opacity-90 transition-colors"
            >
              <Image src="/update-profile.svg" alt="Edit Profile" width={16} height={16} className="w-4 h-4" />
              Update profile
            </div>
            <div
              onClick={() => {
                setPasswordError(null);
                setView("edit-password");
              }}
              className="flex items-center cursor-pointer gap-2 px-6 py-3 bg-[#ef4444] text-white font-bold rounded-xl hover:bg-[#ef4444]/90 transition-colors"
            >
              <Image src="/update-pass.svg" alt="Edit Password" width={16} height={16} className="w-4 h-4" />
              Update password
            </div>
          </div>
        </>
      )}

      {view === "edit-profile" && (
        <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
          <div className="px-6 py-4 border-b border-dark-borderLight bg-[#021424]">
            <h3 className="text-lg font-bold text-white">Update profile</h3>
            <p className="text-xs text-slate-400">Review and update your details as needed</p>
          </div>

          <div className="p-6 space-y-6">
            <div className="w-20 h-20 rounded-2xl overflow-hidden bg-[#021424] border border-dark-borderLight relative">
              <UserAvatar
                name={fullName || displayName}
                size="xl"
                src={avatarSrc}
                initials={avatarPreview ? null : profile.initials}
                className="w-full h-full rounded-none"
              />
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                aria-label="Change profile picture"
                className="absolute bottom-1 right-1 w-6 h-6 bg-primary-lime rounded-full flex items-center justify-center border border-dark-card cursor-pointer"
              >
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="#020d18" strokeWidth="2"><path d="M17 3a2.828 2.828 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5L17 3z"></path></svg>
              </button>
              <input
                ref={fileInputRef}
                type="file"
                accept={ACCEPTED_IMAGE_TYPES.join(",")}
                onChange={handleAvatarPick}
                className="hidden"
              />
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
                  type="tel"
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

            {profileError && (
              <p className="text-xs text-red-400 bg-red-500/10 border border-red-500/30 rounded-lg px-3 py-2">
                {profileError}
              </p>
            )}

            <div className="flex items-center gap-3 pt-2">
              <CustomButton
                title="Save The Changes"
                variant="primary"
                onClick={openProfileToaster}
                loading={isSavingProfile}
                className="!w-auto !inline-flex !text-white"
              />
              <CustomButton
                title="Cancel"
                variant="secondary"
                onClick={() => {
                  resetProfileEdits();
                  setView("main");
                }}
                className="!w-auto !inline-flex"
              />
            </div>
          </div>
        </div>
      )}

      {view === "edit-password" && (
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
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  autoComplete="current-password"
                  placeholder="********"
                  className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none pr-12 text-sm"
                />
                <EyeToggle shown={showOldPassword} onToggle={() => setShowOldPassword(!showOldPassword)} />
              </div>
              <div className="relative">
                <label className="text-slate-300 font-semibold block mb-2 text-xs">New password</label>
                <input
                  type={showNewPassword ? "text" : "password"}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  autoComplete="new-password"
                  placeholder="********"
                  className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none pr-12 text-sm"
                />
                <EyeToggle shown={showNewPassword} onToggle={() => setShowNewPassword(!showNewPassword)} />
              </div>
              <div className="relative md:col-span-2">
                <label className="text-slate-300 font-semibold block mb-2 text-xs">Confirm new password</label>
                <input
                  type={showConfirmPassword ? "text" : "password"}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  autoComplete="new-password"
                  placeholder="********"
                  className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none pr-12 text-sm"
                />
                <EyeToggle shown={showConfirmPassword} onToggle={() => setShowConfirmPassword(!showConfirmPassword)} />
              </div>
            </div>

            {passwordError && (
              <p className="text-xs text-red-400 bg-red-500/10 border border-red-500/30 rounded-lg px-3 py-2">
                {passwordError}
              </p>
            )}

            <div className="flex items-center gap-3 pt-2">
              <CustomButton
                title="Save The Changes"
                variant="primary"
                onClick={openPasswordToaster}
                loading={isSavingPassword}
                className="!w-auto !inline-flex !text-white"
              />
              <CustomButton
                title="Cancel"
                variant="secondary"
                onClick={() => {
                  setCurrentPassword("");
                  setNewPassword("");
                  setConfirmPassword("");
                  setPasswordError(null);
                  setView("main");
                }}
                className="!w-auto !inline-flex"
              />
            </div>
          </div>
        </div>
      )}

      <WarningToaster
        isOpen={profileToasterOpen}
        onClose={() => setProfileToasterOpen(false)}
        onConfirm={handleConfirmProfileSave}
        loading={isSavingProfile}
        title="Save Profile Changes !"
        message="Are you sure you want to update your profile information? Your changes will be applied immediately."
      />
      <WarningToaster
        isOpen={passwordToasterOpen}
        onClose={() => setPasswordToasterOpen(false)}
        onConfirm={handleConfirmPasswordSave}
        loading={isSavingPassword}
        title="Change Password !"
        message="Are you sure you want to update your password? You will need to use the new password the next time you log in."
      />
    </div>
  );
}

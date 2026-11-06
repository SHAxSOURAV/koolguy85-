"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { App } from "antd";
import { useResetPasswordMutation } from "@/redux/features/auth/authApi";
import { clearResetFlow } from "@/redux/features/auth/authSlice";
import { useAppDispatch, useAppSelector } from "@/redux/hooks";
import { getApiErrorMessage } from "@/utils/apiError";

const EyeIcon = () => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>
    <circle cx="12" cy="12" r="3"></circle>
  </svg>
);

const EyeOffIcon = () => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path>
    <line x1="1" y1="1" x2="23" y2="23"></line>
  </svg>
);

export default function SetNewPasswordForm() {
  const router = useRouter();
  const dispatch = useAppDispatch();
  const { message } = App.useApp();
  const { resetEmail, resetOtp, hydrated } = useAppSelector((state) => state.auth);

  const [showNewPassword, setShowNewPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);

  const [resetPassword, { isLoading }] = useResetPasswordMutation();

  // Reaching this step without an email + OTP means the flow was skipped.
  useEffect(() => {
    if (!hydrated) return;
    if (!resetEmail) router.replace("/forgot-password");
    else if (!resetOtp) router.replace("/verify-otp");
  }, [hydrated, resetEmail, resetOtp, router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!newPassword || !confirmPassword) {
      setError("Please fill in both password fields.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    if (!resetEmail || !resetOtp) {
      setError("Your reset session expired. Please request a new code.");
      return;
    }

    try {
      await resetPassword({
        email: resetEmail,
        otp: resetOtp,
        new_password: newPassword,
        confirm_new_password: confirmPassword,
      }).unwrap();

      dispatch(clearResetFlow());
      message.success("Password updated successfully.");
      // The API returns a fresh token pair, so the admin lands straight in.
      window.location.replace("/");
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not reset your password."));
    }
  };

  return (
    <div className="w-full max-w-[720px] bg-[#020d18] border border-[#0a3452] rounded-3xl p-8 shadow-2xl z-10">
      <div className="mb-8">
        <h2 className="text-xl font-bold text-white mb-2">Set New Password</h2>
        <p className="text-xs text-slate-400 leading-relaxed">Create a new password for your account to continue securely.</p>
      </div>

      <form className="space-y-5" onSubmit={handleSubmit}>
        <div>
          <label className="block text-xs font-semibold text-slate-300 mb-2">New Password</label>
          <div className="relative">
            <input
              type={showNewPassword ? "text" : "password"}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              autoComplete="new-password"
              placeholder="••••••••"
              className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white placeholder-slate-500 focus:border-primary-lime outline-none text-sm pr-12"
            />
            <button 
              type="button" 
              onClick={() => setShowNewPassword(!showNewPassword)}
              className="absolute right-4 top-3 text-slate-400 hover:text-white z-10 cursor-pointer p-1"
            >
              {showNewPassword ? <EyeIcon /> : <EyeOffIcon />}
            </button>
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-300 mb-2">Confirm New Password</label>
          <div className="relative">
            <input
              type={showConfirmPassword ? "text" : "password"}
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              autoComplete="new-password"
              placeholder="••••••••"
              className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white placeholder-slate-500 focus:border-primary-lime outline-none text-sm pr-12"
            />
            <button 
              type="button" 
              onClick={() => setShowConfirmPassword(!showConfirmPassword)}
              className="absolute right-4 top-3 text-slate-400 hover:text-white z-10 cursor-pointer p-1"
            >
              {showConfirmPassword ? <EyeIcon /> : <EyeOffIcon />}
            </button>
          </div>
        </div>

        {error && (
          <p className="text-xs text-red-400 bg-red-500/10 border border-red-500/30 rounded-lg px-3 py-2">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={isLoading}
          className="w-full mt-4 py-3.5 px-4 bg-gradient-to-r from-[#74bf22] to-[#009ce3] text-[#020d18] font-bold rounded-xl hover:opacity-90 transition-opacity text-sm disabled:opacity-60 disabled:cursor-not-allowed"
        >
          {isLoading ? "Updating..." : "Update Password"}
        </button>
      </form>
    </div>
  );
}

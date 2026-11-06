"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { App } from "antd";
import { useForgotPasswordMutation } from "@/redux/features/auth/authApi";
import { setResetEmail } from "@/redux/features/auth/authSlice";
import { useAppDispatch } from "@/redux/hooks";
import { getApiErrorMessage } from "@/utils/apiError";

export default function ForgotPasswordForm() {
  const router = useRouter();
  const dispatch = useAppDispatch();
  const { message } = App.useApp();
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);

  const [forgotPassword, { isLoading }] = useForgotPasswordMutation();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!email.trim()) {
      setError("Please enter your registered email address.");
      return;
    }

    try {
      const res = await forgotPassword({ email: email.trim() }).unwrap();
      dispatch(setResetEmail(email.trim()));
      message.success(res?.message || "Verification code sent to your email.");
      router.push("/verify-otp");
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not send the verification code."));
    }
  };

  return (
    <div className="w-full max-w-[720px] bg-[#020d18] border border-[#0a3452] rounded-3xl p-8 shadow-2xl z-10">
      <div className="mb-8">
        <h2 className="text-xl font-bold text-white mb-2">Forgot Password</h2>
        <p className="text-xs text-slate-400 leading-relaxed">Enter your registered email address and we&apos;ll send you a verification code to reset your password.</p>
      </div>

      <form className="space-y-6" onSubmit={handleSubmit}>
        <div>
          <label className="block text-xs font-semibold text-slate-300 mb-2">Email Address</label>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
            placeholder="Enter your email address"
            className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white placeholder-slate-500 focus:border-primary-lime outline-none text-sm"
          />
        </div>

        {error && (
          <p className="text-xs text-red-400 bg-red-500/10 border border-red-500/30 rounded-lg px-3 py-2">
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={isLoading}
          className="w-full py-3.5 px-4 bg-gradient-to-r from-[#74bf22] to-[#009ce3] text-[#020d18] font-bold rounded-xl hover:opacity-90 transition-opacity text-sm disabled:opacity-60 disabled:cursor-not-allowed"
        >
          {isLoading ? "Sending..." : "Send Verification Code"}
        </button>
      </form>
    </div>
  );
}

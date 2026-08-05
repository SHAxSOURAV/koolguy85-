"use client";

import React from "react";
import Link from "next/link";

export default function ForgotPasswordForm() {
  return (
    <div className="w-full max-w-[720px] bg-[#020d18] border border-[#0a3452] rounded-3xl p-8 shadow-2xl z-10">
      <div className="mb-8">
        <h2 className="text-xl font-bold text-white mb-2">Forgot Password</h2>
        <p className="text-xs text-slate-400 leading-relaxed">Enter your registered email address and we'll send you a verification code to reset your password.</p>
      </div>

      <form className="space-y-6" onSubmit={(e) => e.preventDefault()}>
        <div>
          <label className="block text-xs font-semibold text-slate-300 mb-2">Email Address</label>
          <input
            type="email"
            placeholder="Enter your email address"
            className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white placeholder-slate-500 focus:border-primary-lime outline-none text-sm"
          />
        </div>

        <Link href="/verify-otp" className="block">
          <button
            type="button"
            className="w-full py-3.5 px-4 bg-gradient-to-r from-[#74bf22] to-[#009ce3] text-[#020d18] font-bold rounded-xl hover:opacity-90 transition-opacity text-sm"
          >
            Send Verification Code
          </button>
        </Link>
      </form>
    </div>
  );
}

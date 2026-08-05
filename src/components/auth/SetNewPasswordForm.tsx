"use client";

import React from "react";
import Link from "next/link";

export default function SetNewPasswordForm() {
  return (
    <div className="w-full max-w-[720px] bg-[#020d18] border border-[#0a3452] rounded-3xl p-8 shadow-2xl z-10">
      <div className="mb-8">
        <h2 className="text-xl font-bold text-white mb-2">Set New Password</h2>
        <p className="text-xs text-slate-400 leading-relaxed">Create a new password for your account to continue securely.</p>
      </div>

      <form className="space-y-5" onSubmit={(e) => e.preventDefault()}>
        <div>
          <label className="block text-xs font-semibold text-slate-300 mb-2">New Password</label>
          <div className="relative">
            <input
              type="password"
              placeholder="••••••••"
              className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white placeholder-slate-500 focus:border-primary-lime outline-none text-sm"
            />
            <button type="button" className="absolute right-4 top-3.5 text-slate-500 hover:text-slate-300">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle></svg>
            </button>
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-300 mb-2">Confirm New Password</label>
          <div className="relative">
            <input
              type="password"
              placeholder="••••••••"
              className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white placeholder-slate-500 focus:border-primary-lime outline-none text-sm"
            />
            <button type="button" className="absolute right-4 top-3.5 text-slate-500 hover:text-slate-300">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle></svg>
            </button>
          </div>
        </div>

        <Link href="/login" className="block mt-4">
          <button
            type="button"
            className="w-full py-3.5 px-4 bg-gradient-to-r from-[#74bf22] to-[#009ce3] text-[#020d18] font-bold rounded-xl hover:opacity-90 transition-opacity mt-2 text-sm"
          >
            Update Password
          </button>
        </Link>
      </form>
    </div>
  );
}

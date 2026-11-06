"use client";

import React from "react";
import Link from "next/link";

export default function AccessDeniedCard() {
  return (
    <div className="w-full max-w-[720px] bg-[#021424] border border-[#0a3452] rounded-3xl p-8 shadow-2xl z-10 flex flex-col items-center text-center">
      <div className="w-14 h-14 bg-[#3d161a] rounded-2xl flex items-center justify-center mb-6 border border-[#7a2228]">
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#ff5252" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <rect x="2" y="3" width="20" height="14" rx="2" ry="2"></rect>
          <line x1="8" y1="21" x2="16" y2="21"></line>
          <line x1="12" y1="17" x2="12" y2="21"></line>
          <rect x="15" y="7" width="4" height="6" rx="1"></rect>
          <path d="M17 7v-1a2 2 0 1 0-4 0v1"></path>
        </svg>
      </div>

      <h2 className="text-lg font-bold text-white mb-3">Account Access Denied !</h2>
      <p className="text-xs text-slate-400 leading-relaxed mb-8">
        Unfortunately, your admin credentials are blocked or invalid. Please contact the developer team for assistance.
      </p>

      <Link href="/login" className="w-full">
        <button
          type="button"
          className="w-full py-3.5 px-4 bg-gradient-to-r from-[#74bf22] to-[#009ce3] text-white font-bold rounded-xl hover:opacity-90 transition-opacity text-sm"
        >
          Go Back Login
        </button>
      </Link>
    </div>
  );
}

"use client";

import React from "react";
import CustomButton from "@/components/common/CustomButton";

interface ErrorStateProps {
  message: string;
  onRetry?: () => void;
  className?: string;
}

/** Consistent inline failure panel for any failed RTK Query request. */
export function ErrorState({ message, onRetry, className = "" }: ErrorStateProps) {
  return (
    <div
      role="alert"
      className={`flex flex-col items-center justify-center gap-3 rounded-2xl border border-[#7a2228] bg-[#3d161a]/40 px-6 py-10 text-center ${className}`}
    >
      <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#ff5252" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <circle cx="12" cy="12" r="10" />
        <line x1="12" y1="8" x2="12" y2="12" />
        <line x1="12" y1="16" x2="12.01" y2="16" />
      </svg>
      <p className="max-w-md text-xs text-slate-300">{message}</p>
      {onRetry && (
        <CustomButton title="Try again" function={onRetry} variant="secondary" className="!py-2 !px-5 text-xs" />
      )}
    </div>
  );
}

/** Neutral placeholder for a successful request that returned nothing. */
export function EmptyState({ message, className = "" }: { message: string; className?: string }) {
  return (
    <div className={`rounded-2xl border border-dark-borderLight bg-dark-card/60 px-6 py-10 text-center ${className}`}>
      <p className="text-xs text-slate-400">{message}</p>
    </div>
  );
}

/** Rectangular shimmer block used to compose loading placeholders. */
export function SkeletonBlock({ className = "" }: { className?: string }) {
  return <div className={`animate-pulse rounded-xl bg-[#0a3452] ${className}`} />;
}

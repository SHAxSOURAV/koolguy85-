"use client";

import React, { useState } from "react";
import { useGetSubscriptionPlansQuery } from "@/redux/features/subscription/subscriptionApi";

export default function RevenueCatInfoBanner() {
  const { data, isLoading } = useGetSubscriptionPlansQuery();
  const [showPolicy, setShowPolicy] = useState(false);

  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl px-5 py-3.5 mb-6 shadow-none transition-all">
      {/* Sleek compact single-row header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        {/* Left: Title & Live Integration Status Badges */}
        <div className="flex items-center gap-2.5 flex-wrap">
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-primary-lime animate-pulse" />
            <h3 className="text-sm font-bold text-white tracking-wide">
              RevenueCat Paywall Policy
            </h3>
          </div>

          <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-[#0c4728]/70 text-[#2ce67a] border border-[#16693d]">
            14-Day Free Trial
          </span>

          <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-[#003b5c]/70 text-[#38bdf8] border border-[#009ce3]">
            Entitlement: {data?.entitlement_id ?? "gi_premium"}
          </span>
        </div>

        {/* Right: Live In-App Plans Pill Badges + Policy Details Toggle */}
        <div className="flex items-center gap-3 shrink-0 flex-wrap">
          {isLoading ? (
            <div className="w-48 h-7 bg-[#021424] border border-[#0a3452] rounded-full animate-pulse" />
          ) : (
            <div className="flex items-center gap-2 flex-wrap">
              {data?.plans?.map((plan) => (
                <div
                  key={plan.id}
                  className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#021424] border border-[#0a3452] text-xs"
                >
                  <span className="font-bold text-white">{plan.name}:</span>
                  <span className="font-extrabold text-primary-lime">{plan.price_formatted}</span>
                  {plan.savings_badge && (
                    <span className="px-1.5 py-0.2 rounded-full text-[9px] font-black bg-primary-lime text-[#020d18]">
                      {plan.savings_badge}
                    </span>
                  )}
                </div>
              ))}
            </div>
          )}

          {/* Toggle button to expand policy explanation */}
          <button
            type="button"
            onClick={() => setShowPolicy((prev) => !prev)}
            className="text-xs font-semibold text-slate-400 hover:text-white transition-colors flex items-center gap-1 px-2 py-1 rounded-lg hover:bg-[#021424]"
          >
            <span>{showPolicy ? "Hide Policy" : "Policy Details"}</span>
            <span
              className={`transform transition-transform text-[10px] ${showPolicy ? "rotate-180" : ""
                }`}
            >
              ▼
            </span>
          </button>
        </div>
      </div>

      {/* Expandable policy description drawer */}
      {showPolicy && (
        <div className="pt-3 mt-3 border-t border-dark-border/40 text-xs text-slate-300 leading-relaxed animate-fadeIn">
          <p>
            {data?.trial_policy_note ??
              "All new users get 14 days of free, full-access trial across all features. After 14 days, feature endpoints return a 403 Paywall error unless an active subscription is detected."}
          </p>
        </div>
      )}
    </div>
  );
}

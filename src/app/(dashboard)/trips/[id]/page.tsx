"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import Image from "next/image";
import TripInfoCards from "@/components/trips/TripInfoCards";
import TripTimelineCard from "@/components/trips/TripTimelineCard";
import ConfirmedBuddiesTable from "@/components/trips/ConfirmedBuddiesTable";
import CustomButton from "@/components/common/CustomButton";
import { WarningToaster } from "@/components/toaster";

export default function TripDetailPage() {
  const router = useRouter();
  const [removeOpen, setRemoveOpen] = useState(false);
  const [isRemoved, setIsRemoved] = useState(false);

  const handleRemove = () => {
    setIsRemoved(true);
    setRemoveOpen(false);
  };
  
  const requirements = [
    "Fishing rod & reel",
    "Artificial bait",
    "Life jacket",
    "Sunscreen",
    "Drinking water",
    "Snacks",
    "Fishing license",
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3 mb-2">
        <button
          onClick={() => router.back()}
          className="flex items-center gap-2 text-xl font-bold text-white hover:text-primary-lime transition-colors"
        >
          <span className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity">
            <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
          </span>
          <span>Trip Details</span>
        </button>
      </div>

      <div className="w-full max-w-lg h-48 sm:h-64 rounded-2xl overflow-hidden bg-[#041c2e] border border-dark-borderLight relative flex items-center justify-center">
        <div className="absolute inset-0 bg-gradient-to-t from-[#020d18] via-transparent to-transparent z-10" />
        <img 
          src="https://img.freepik.com/free-photo/man-fishing-on-lake_23-2148154569.jpg" 
          alt="Trip Hero" 
          className="w-full h-full object-cover z-0"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <TripInfoCards />

          <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
            <div className="bg-[#021424] px-5 py-3 border-b border-dark-border/60">
              <h3 className="text-sm font-bold text-white">What to Bring</h3>
            </div>
            <ul className="p-5 space-y-2 text-xs text-slate-300">
              {requirements.map((item, idx) => (
                <li key={idx} className="flex items-center gap-2">
                  <span className="w-1.5 h-1.5 rounded-full bg-primary-lime" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>

          <ConfirmedBuddiesTable />

          <CustomButton
            title={isRemoved ? "Trip Removed" : "Remove Trip"}
            function={() => setRemoveOpen(true)}
            variant="danger"
            disabled={isRemoved}
            icon={!isRemoved ? <TrashIcon /> : undefined}
            className={`!px-8 !py-3.5 !rounded-xl font-bold ${isRemoved ? "!bg-[#713435] !border-transparent !text-[#ff6267] !cursor-default !opacity-100" : "!bg-[#f83f45] !border-[#f83f45] !text-white"}`}
          />
        </div>

        <div>
          <TripTimelineCard />
        </div>
      </div>

      <WarningToaster
        isOpen={removeOpen}
        onClose={() => setRemoveOpen(false)}
        onConfirm={handleRemove}
        title="Remove Trip?"
        message="Are you sure you want to remove this trip? This action cannot be undone."
        confirmText="Remove Trip"
      />
    </div>
  );
}

function TrashIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M3 6h18" /><path d="M8 6V4h8v2" /><path d="M19 6l-1 14H6L5 6" /><path d="M10 11v5M14 11v5" />
    </svg>
  );
}

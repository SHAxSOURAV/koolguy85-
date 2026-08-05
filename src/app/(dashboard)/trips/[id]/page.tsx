"use client";

import React from "react";
import { useRouter } from "next/navigation";
import Image from "next/image";
import TripInfoCards from "@/components/trips/TripInfoCards";
import TripTimelineCard from "@/components/trips/TripTimelineCard";
import ConfirmedBuddiesTable from "@/components/trips/ConfirmedBuddiesTable";

export default function TripDetailPage() {
  const router = useRouter();
  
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
        </div>

        <div>
          <TripTimelineCard />
        </div>
      </div>
    </div>
  );
}

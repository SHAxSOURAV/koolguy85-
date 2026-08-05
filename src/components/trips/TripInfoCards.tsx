import React from "react";
import StatusBadge from "@/components/common/StatusBadge";

export default function TripInfoCards() {
  return (
    <div className="space-y-6">
      <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
        <div className="bg-[#021424] px-5 py-3 border-b border-dark-border/60">
          <h3 className="text-sm font-bold text-white">Basic Information</h3>
        </div>
        <div className="p-5 grid grid-cols-2 gap-4 text-xs">
          <div>
            <span className="text-slate-400 block mb-1 ">Trip Title</span>
            <span className="font-semibold text-white">Morning Bass Fishing Adventure</span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1 ">Organizer</span>
            <span className="font-semibold text-slate-200">@HookedUp_Jay</span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1 ">Trip Created On</span>
            <span className="font-semibold text-white">20 Aug 2026</span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1 ">Status</span>
            <StatusBadge status="Active" className="!px-2.5 !py-0.5 !text-[11px]" />
          </div>
        </div>
      </div>

      <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
        <div className="bg-[#021424] px-5 py-3 border-b border-dark-border/60">
          <h3 className="text-sm font-bold text-white">Trip Description</h3>
        </div>
        <div className="p-5 text-xs text-slate-300 leading-relaxed">
          What a perfect day for a fishing trip! The sun is shining, the water is calm, and the fish are waiting. Grab your gear and head out to a new spot for a relaxing day by the lake.
        </div>
      </div>

      <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
        <div className="bg-[#021424] px-5 py-3 border-b border-dark-border/60">
          <h3 className="text-sm font-bold text-white">Trip Information</h3>
        </div>
        <div className="p-5 grid grid-cols-2 gap-y-4 gap-x-6 text-xs">
          <div>
            <span className="text-slate-400 block mb-1 ">Fishing From</span>
            <span className="font-semibold text-white">Boat</span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1 ">Meeting Point</span>
            <span className="font-semibold text-slate-200">1200 Marina Blvd, Sunnyvale, CA</span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1 ">Water Type</span>
            <span className="font-semibold text-white">Freshwater</span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1 ">Skill Level</span>
            <span className="font-semibold text-slate-200">Intermediate</span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1 ">Trip Date</span>
            <span className="font-semibold text-white">27 Aug 2026</span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1 ">Trip Time</span>
            <span className="font-semibold text-slate-200">06:20 AM</span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1 ">RSVP By</span>
            <span className="font-semibold text-white">27 Aug 2026</span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1 ">Participants</span>
            <span className="font-semibold text-slate-200">3 / 5</span>
          </div>
        </div>
      </div>
    </div>
  );
}

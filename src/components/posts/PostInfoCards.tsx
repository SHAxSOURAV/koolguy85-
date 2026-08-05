import React from "react";

export default function PostInfoCards() {
  return (
    <div className="space-y-6">
      <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none ">
        <div className="bg-[#021424] px-5 py-3 border-b border-dark-border/60">
          <h3 className="text-sm font-bold text-white">Post Information</h3>
        </div>
        <div className="p-5 grid grid-cols-2 gap-4 text-xs">
          <div>
            <span className="text-slate-400 block mb-1 ">Posted By</span>
            <span className="font-semibold text-white">@RobertJunior</span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1 ">Posted On</span>
            <span className="font-semibold text-slate-200">27 Aug 2026 - 06:20 AM</span>
          </div>
        </div>
      </div>

      <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none ">
        <div className="bg-[#021424] px-5 py-3 border-b border-dark-border/60">
          <h3 className="text-sm font-bold text-white">Caption</h3>
        </div>
        <div className="p-5 text-xs text-slate-300 leading-relaxed">
          Today is an amazing day for fishing! The sun is shining, the water is calm, and the fish are biting... Grab your gear and head out to your favorite spot for a relaxing day on the water.
        </div>
      </div>
    </div>
  );
}

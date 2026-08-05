import React from "react";
import StatusBadge from "@/components/common/StatusBadge";
import { VerificationItem } from "@/types";

interface VerificationUserCardProps {
  user?: VerificationItem;
}

export default function VerificationUserCard({ user }: VerificationUserCardProps) {
  const name = user?.name || "Roberts Junior";
  const email = user?.email || "robert@canaletto.com";
  const username = user?.username || "@John Alex";
  const address = user?.address || "Maple Street, New York";
  const experienceLevel = user?.experienceLevel || "Beginner";
  const joinedOn = user?.submittedOn || "14 July 2025";
  const status = user?.status || "Active";

  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none ">
      <div className="bg-[#021424] px-5 py-3 border-b border-dark-border/60">
        <h3 className="text-sm font-bold text-white">User Details</h3>
      </div>
      <div className="p-5 grid grid-cols-2 gap-y-4 gap-x-6 text-xs">
        <div>
          <span className="text-slate-400 block mb-1">Name</span>
          <span className="font-semibold text-white">{name}</span>
        </div>
        <div>
          <span className="text-slate-400 block mb-1">Email</span>
          <span className="font-semibold text-white">{email}</span>
        </div>
        <div>
          <span className="text-slate-400 block mb-1">Username</span>
          <span className="font-semibold text-white">{username}</span>
        </div>
        <div>
          <span className="text-slate-400 block mb-1">Full Address</span>
          <span className="font-semibold text-white">{address}</span>
        </div>
        <div>
          <span className="text-slate-400 block mb-1">Experience Level</span>
          <span className="font-semibold text-white">{experienceLevel}</span>
        </div>
        <div>
          <span className="text-slate-400 block mb-1">Joined On</span>
          <span className="font-semibold text-white">{joinedOn}</span>
        </div>
        <div>
          <span className="text-slate-400 block mb-1">verification status</span>
          <span className={`font-bold ${status === "Approved" || status === "Active" ? "text-primary-lime" : "text-[#ff5252]"}`}>
            {status === "Approved" || status === "Active" ? "Verified" : "Unverified"}
          </span>
        </div>
        <div>
          <span className="text-slate-400 block mb-1">Status</span>
          <StatusBadge status={status} />
        </div>
      </div>
    </div>
  );
}

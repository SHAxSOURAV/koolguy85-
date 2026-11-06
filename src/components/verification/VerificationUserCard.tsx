import React from "react";
import StatusBadge from "@/components/common/StatusBadge";
import type { VerificationRequest } from "@/types/verification";
import { formatDate } from "@/utils/user";
import {
  applicantAddress,
  applicantName,
  verificationStatusLabel,
  verificationStatusTone,
} from "@/utils/verification";

interface VerificationUserCardProps {
  request: VerificationRequest;
}

export default function VerificationUserCard({ request }: VerificationUserCardProps) {
  const details = request.user_details;
  const isApproved = request.status === "approved";

  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none ">
      <div className="bg-[#021424] px-5 py-3 border-b border-dark-border/60">
        <h3 className="text-sm font-bold text-white">User Details</h3>
      </div>
      <div className="p-5 grid grid-cols-2 gap-y-4 gap-x-6 text-xs">
        <div>
          <span className="text-slate-400 block mb-1">Name</span>
          <span className="font-semibold text-white">{applicantName(details)}</span>
        </div>
        <div>
          <span className="text-slate-400 block mb-1">Email</span>
          <span className="font-semibold text-white">{details?.email || "—"}</span>
        </div>
        <div>
          <span className="text-slate-400 block mb-1">Username</span>
          <span className="font-semibold text-white">{details?.username || "—"}</span>
        </div>
        <div>
          <span className="text-slate-400 block mb-1">City, State</span>
          <span className="font-semibold text-white">{applicantAddress(details)}</span>
        </div>
        <div>
          <span className="text-slate-400 block mb-1">Submitted On</span>
          <span className="font-semibold text-white">{formatDate(request.created_at)}</span>
        </div>
        <div>
          <span className="text-slate-400 block mb-1">Last Updated</span>
          <span className="font-semibold text-white">{formatDate(request.updated_at)}</span>
        </div>
        <div>
          <span className="text-slate-400 block mb-1">Verification status</span>
          <span className={`font-bold ${isApproved ? "text-primary-lime" : "text-[#ff5252]"}`}>
            {isApproved ? "Verified" : "Unverified"}
          </span>
        </div>
        <div>
          <span className="text-slate-400 block mb-1">Account Status</span>
          {details?.is_blocked ? (
            <StatusBadge status="Blocked" />
          ) : (
            <StatusBadge
              status={verificationStatusTone(request.status)}
              label={verificationStatusLabel(request.status)}
            />
          )}
        </div>
      </div>
    </div>
  );
}

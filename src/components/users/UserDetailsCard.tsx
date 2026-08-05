import React from "react";
import UserAvatar from "@/components/common/UserAvatar";
import StatusBadge from "@/components/common/StatusBadge";
import { UserStatus } from "@/types";

interface UserDetailsCardProps {
  name: string;
  username: string;
  email: string;
  address: string;
  experienceLevel: string;
  joinedOn: string;
  verificationStatus: "Verified" | "Unverified";
  status: UserStatus;
}

export default function UserDetailsCard({
  name,
  username,
  email,
  address,
  experienceLevel,
  joinedOn,
  verificationStatus,
  status,
}: UserDetailsCardProps) {
  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none mb-6 ">
      <div className="bg-[#021424] px-6 py-3 border-b border-dark-border/60">
        <h2 className="text-base font-bold text-white tracking-wide">
          User Details
        </h2>
      </div>

      <div className="p-6 space-y-6">
        <div className="flex items-center gap-4">
          <UserAvatar 
            name={name} 
            size="lg" 
            className="w-14 h-14 text-lg" 
            src="https://img.freepik.com/free-photo/handsome-young-man-with-new-stylish-haircut_176420-19637.jpg"
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-y-4 gap-x-8 text-sm">
          <div>
            <span className="text-xs font-medium text-slate-400 block mb-0.5 ">Name</span>
            <span className="font-semibold text-white">{name}</span>
          </div>
          <div>
            <span className="text-xs font-medium text-slate-400 block mb-0.5 ">Email</span>
            <span className="font-semibold text-slate-200">{email}</span>
          </div>
          <div>
            <span className="text-xs font-medium text-slate-400 block mb-0.5 ">Username</span>
            <span className="font-semibold text-white">{username}</span>
          </div>
          <div>
            <span className="text-xs font-medium text-slate-400 block mb-0.5 ">Full Address</span>
            <span className="font-semibold text-slate-200">{address}</span>
          </div>
          <div>
            <span className="text-xs font-medium text-slate-400 block mb-0.5 ">Experience Level</span>
            <span className="font-semibold text-white">{experienceLevel}</span>
          </div>
          <div>
            <span className="text-xs font-medium text-slate-400 block mb-0.5 ">Joined On</span>
            <span className="font-semibold text-slate-200">{joinedOn}</span>
          </div>
          <div>
            <span className="text-xs font-medium text-slate-400 block mb-0.5 ">Verification status</span>
            <span
              className={`font-semibold ${
                verificationStatus === "Verified" ? "text-primary-lime" : "text-[#ff5252]"
              }`}
            >
              {verificationStatus}
            </span>
          </div>
          <div>
            <span className="text-xs font-medium text-slate-400 block mb-0.5 ">Status</span>
            <StatusBadge status={status} />
          </div>
        </div>
      </div>
    </div>
  );
}

import React from "react";
import StatusBadge from "@/components/common/StatusBadge";
import { UserStatus } from "@/types";

interface UserDetailsCardProps {
  name: string;
  username: string;
  email: string;
  phoneNumber?: string | null;
  cityState?: string;
  /** Backwards compatibility fallback */
  address?: string;
  experienceLevel: string;
  favoriteFishing?: string[] | null;
  joinedOn: string;
  verificationStatus: "Verified" | "Unverified";
  status: UserStatus;
  /** Shown only when the account is blocked or hidden with a recorded reason. */
  note?: string | null;
}

export default function UserDetailsCard({
  name,
  username,
  email,
  phoneNumber,
  cityState,
  address,
  experienceLevel,
  favoriteFishing,
  joinedOn,
  verificationStatus,
  status,
  note,
}: UserDetailsCardProps) {
  const displayCityState = cityState || address || "—";
  const hasPhoneNumber = Boolean(
    phoneNumber &&
      phoneNumber.trim() !== "" &&
      phoneNumber !== "—" &&
      phoneNumber !== "null"
  );

  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none mb-6 ">
      <div className="bg-[#021424] px-6 py-3 border-b border-dark-border/60">
        <h2 className="text-base font-bold text-white tracking-wide">
          User Details
        </h2>
      </div>

      <div className="p-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-y-4 gap-x-8 text-sm">
          {/* Left Column */}
          <div className="space-y-4">
            <div>
              <span className="text-xs font-medium text-slate-400 block mb-0.5 ">Name</span>
              <span className="font-semibold text-white">{name}</span>
            </div>
            <div>
              <span className="text-xs font-medium text-slate-400 block mb-0.5 ">Username</span>
              <span className="font-semibold text-white">{username}</span>
            </div>
            <div>
              <span className="text-xs font-medium text-slate-400 block mb-0.5 ">City, State</span>
              <span className="font-semibold text-slate-200">{displayCityState}</span>
            </div>
            <div>
              <span className="text-xs font-medium text-slate-400 block mb-0.5 ">Joined On</span>
              <span className="font-semibold text-slate-200">{joinedOn}</span>
            </div>
            <div>
              <span className="text-xs font-medium text-slate-400 block mb-0.5 ">Status</span>
              <StatusBadge status={status} />
            </div>
          </div>

          {/* Right Column */}
          <div className="space-y-4">
            <div>
              <span className="text-xs font-medium text-slate-400 block mb-0.5 ">Email</span>
              <span className="font-semibold text-slate-200">{email}</span>
            </div>
            {hasPhoneNumber && (
              <div>
                <span className="text-xs font-medium text-slate-400 block mb-0.5 ">Phone Number</span>
                <span className="font-semibold text-slate-200">{phoneNumber}</span>
              </div>
            )}
            <div>
              <span className="text-xs font-medium text-slate-400 block mb-0.5 ">Experience Level</span>
              <span className="font-semibold text-white">{experienceLevel}</span>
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
            {favoriteFishing && favoriteFishing.length > 0 && (
              <div>
                <span className="text-xs font-medium text-slate-400 block mb-1">Favorite Fishing</span>
                <div className="flex flex-wrap gap-1.5">
                  {favoriteFishing.map((item, idx) => (
                    <span
                      key={idx}
                      className="inline-block px-2.5 py-0.5 rounded-full text-xs font-medium bg-[#021424] text-primary-lime border border-primary-lime/30 capitalize"
                    >
                      {item}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>

        {note && (
          <p className="mt-5 rounded-xl border border-[#7a2228] bg-[#3d161a]/40 px-4 py-3 text-xs text-slate-300">
            {note}
          </p>
        )}
      </div>
    </div>
  );
}

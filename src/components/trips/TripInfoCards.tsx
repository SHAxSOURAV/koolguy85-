import React from "react";
import StatusBadge from "@/components/common/StatusBadge";
import type { TripDetailData } from "@/types/content";
import { formatDateTime } from "@/utils/datetime";

interface TripInfoCardsProps {
  trip?: TripDetailData | null;
}

export default function TripInfoCards({ trip }: TripInfoCardsProps) {
  if (!trip) return null;

  const organizerName =
    trip.owner?.owner_username
      ? trip.owner.owner_username.startsWith("@")
        ? trip.owner.owner_username
        : `@${trip.owner.owner_username}`
      : trip.owner?.owner_name || "—";

  const totalParticipants = (trip.total_member_already_join ?? 0) + (trip.open_spots ?? 0);
  const participantStr = `${trip.total_member_already_join ?? 0} / ${totalParticipants || trip.open_spots || 0}`;

  return (
    <div className="space-y-6">
      {/* Basic Information */}
      <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
        <div className="bg-[#021424] px-5 py-3 border-b border-dark-border/60">
          <h3 className="text-sm font-bold text-white">Basic Information</h3>
        </div>
        <div className="p-5 grid grid-cols-2 gap-4 text-xs">
          <div>
            <span className="text-slate-400 block mb-1">Trip Title</span>
            <span className="font-semibold text-white">{trip.trip_name || "Untitled Trip"}</span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1">Organizer</span>
            <span className="font-semibold text-slate-200">{organizerName}</span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1">Trip Created On</span>
            <span className="font-semibold text-white">
              {formatDateTime(trip.created_at)}
            </span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1">Status</span>
            <StatusBadge
              status={
                trip.status?.toLowerCase() === "upcoming"
                  ? "Active"
                  : trip.status?.toLowerCase() === "completed"
                    ? "Approved"
                    : "Pending"
              }
              label={trip.status || "Pending"}
              className="!px-2.5 !py-0.5 !text-[11px] capitalize"
            />
          </div>
        </div>
      </div>

      {/* Trip Description */}
      <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
        <div className="bg-[#021424] px-5 py-3 border-b border-dark-border/60">
          <h3 className="text-sm font-bold text-white">Trip Description</h3>
        </div>
        <div className="p-5 text-xs text-slate-300 leading-relaxed whitespace-pre-line">
          {trip.description || "No description provided for this trip."}
        </div>
      </div>

      {/* Trip Information */}
      <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
        <div className="bg-[#021424] px-5 py-3 border-b border-dark-border/60">
          <h3 className="text-sm font-bold text-white">Trip Information</h3>
        </div>
        <div className="p-5 grid grid-cols-2 gap-y-4 gap-x-6 text-xs">
          <div>
            <span className="text-slate-400 block mb-1">Fishing From</span>
            <span className="font-semibold text-white capitalize">
              {trip.fishing_from || "Shore"}
              {trip.boat_type ? ` (${trip.boat_type})` : ""}
            </span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1">Meeting Point</span>
            <span className="font-semibold text-slate-200">
              {trip.meeting_address || "Not specified"}
            </span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1">Water Type</span>
            <span className="font-semibold text-white capitalize">
              {trip.water_type || "Not specified"}
            </span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1">Skill Level</span>
            <span className="font-semibold text-slate-200 capitalize">
              {trip.required_skill_level || "Any"}
            </span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1">Trip Date</span>
            <span className="font-semibold text-white">{trip.date || "—"}</span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1">Trip Time</span>
            <span className="font-semibold text-slate-200">{trip.time || "—"}</span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1">RSVP Deadline</span>
            <span className="font-semibold text-white">
              {trip.rsvp_deadline ? formatDateTime(trip.rsvp_deadline) : "—"}
            </span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1">Participants / Spots</span>
            <span className="font-semibold text-slate-200">{participantStr}</span>
          </div>
        </div>
      </div>
    </div>
  );
}

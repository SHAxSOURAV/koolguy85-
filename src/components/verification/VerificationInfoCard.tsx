"use client";

import React, { useState } from "react";
import StatusBadge from "@/components/common/StatusBadge";
import IdPhotoModal from "@/components/verification/IdPhotoModal";
import type { VerificationRequest } from "@/types/verification";
import {
  formatIdType,
  verificationStatusLabel,
  verificationStatusTone,
} from "@/utils/verification";

interface VerificationInfoCardProps {
  request: VerificationRequest;
}

/** The three documents the applicant uploads, in review order. */
const DOCUMENT_SLOTS = [
  { key: "id_front_url", label: "Upload ID (Front)" },
  { key: "id_back_url", label: "Upload ID (Back)" },
  { key: "selfie_url", label: "Selfie" },
] as const;

export default function VerificationInfoCard({ request }: VerificationInfoCardProps) {
  const [activeImageSrc, setActiveImageSrc] = useState<string | null>(null);

  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none ">
      <div className="bg-[#021424] px-5 py-3 border-b border-dark-border/60">
        <h3 className="text-sm font-bold text-white">Verification Information</h3>
      </div>
      <div className="p-5 space-y-5 text-xs">
        <div className="grid grid-cols-2 gap-4">
          <div>
            <span className="text-slate-400 block mb-1">Identification Type</span>
            <span className="font-semibold text-white">{formatIdType(request.id_type)}</span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1">Verification Status</span>
            <StatusBadge
              status={verificationStatusTone(request.status)}
              label={verificationStatusLabel(request.status)}
            />
          </div>
          <div>
            <span className="text-slate-400 block mb-1">Accuracy Declared</span>
            <span className={`font-semibold ${request.is_agree_accurate ? "text-primary-lime" : "text-[#ff5252]"}`}>
              {request.is_agree_accurate ? "Yes" : "No"}
            </span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1">Queue</span>
            <span className="font-semibold text-white">
              {request.is_hidden ? "Hidden" : "Active review queue"}
            </span>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-4 pt-2 sm:grid-cols-3">
          {DOCUMENT_SLOTS.map((slot) => {
            const url = request[slot.key];
            return (
              <div key={slot.key}>
                <span className="text-slate-400 block mb-2">{slot.label}</span>
                {url ? (
                  <button
                    onClick={() => setActiveImageSrc(url)}
                    aria-label={`View ${slot.label}`}
                    className="w-24 h-16 rounded-xl border border-dark-borderLight hover:border-primary-lime transition-all overflow-hidden group cursor-pointer block"
                  >
                    {/* Remote S3 host, and the modal needs the raw file: plain img keeps
                        this independent of next/image remotePatterns config. */}
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img
                      src={url}
                      alt={slot.label}
                      className="w-full h-full object-cover group-hover:scale-105 transition-transform"
                    />
                  </button>
                ) : (
                  <div className="w-24 h-16 rounded-xl border border-dashed border-dark-borderLight flex items-center justify-center text-[10px] text-slate-500">
                    Not uploaded
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      <IdPhotoModal
        isOpen={activeImageSrc !== null}
        onClose={() => setActiveImageSrc(null)}
        imageSrc={activeImageSrc ?? undefined}
      />
    </div>
  );
}

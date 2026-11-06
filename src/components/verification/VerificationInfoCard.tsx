"use client";

import React, { useState } from "react";
import StatusBadge from "@/components/common/StatusBadge";
import IdPhotoModal from "@/components/verification/IdPhotoModal";
import type { VerificationRequest } from "@/types/verification";
import { formatDate } from "@/utils/user";
import {
  formatIdType,
  verificationStatusLabel,
  verificationStatusTone,
} from "@/utils/verification";

interface VerificationInfoCardProps {
  request: VerificationRequest;
}


export default function VerificationInfoCard({ request }: VerificationInfoCardProps) {
  const [activeImageSrc, setActiveImageSrc] = useState<string | null>(null);

  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none ">
      <div className="bg-[#021424] px-5 py-3 border-b border-dark-border/60 flex items-center justify-between">
        <h3 className="text-sm font-bold text-white">Verification Information</h3>
        {request.files_purged && (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-[#571818]/60 text-[#ff8080] border border-[#8a2424]/60">
            <span>🗑️</span>
            <span>Documents Purged</span>
          </span>
        )}
      </div>

      {request.files_purged && (
        <div className="bg-[#2a1215] border-b border-[#5e1f26] px-5 py-2 flex items-center justify-between text-xs text-[#ff8080]">
          <span className="flex items-center gap-1.5 font-medium">
            <span>Notice:</span>
            <span>NID card and selfie image files have been permanently deleted from storage.</span>
          </span>
          {request.files_purged_at && (
            <span className="text-[11px] text-slate-400">
              Purged: {formatDate(request.files_purged_at)}
            </span>
          )}
        </div>
      )}

      <div className="p-5 space-y-5 text-xs">
        <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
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
          {request.rejected_at && (
            <div>
              <span className="text-slate-400 block mb-1">Rejected On</span>
              <span className="font-semibold text-[#ff8080]">
                {formatDate(request.rejected_at)}
              </span>
            </div>
          )}
          {request.files_purged && (
            <div>
              <span className="text-slate-400 block mb-1">Document Storage</span>
              <span className="font-semibold text-slate-400">
                Purged from S3
              </span>
            </div>
          )}
        </div>

        {(() => {
          const isPassport = request.id_type?.toLowerCase() === "passport";
          const showBackSlot = !isPassport && Boolean(request.id_back_url);
          const documentSlots = [
            { key: "id_front_url" as const, label: "Upload ID (Front)" },
            ...(showBackSlot ? [{ key: "id_back_url" as const, label: "Upload ID (Back - Optional)" }] : []),
            { key: "selfie_url" as const, label: "Selfie" },
          ];

          return (
            <div
              className={`grid grid-cols-2 gap-4 pt-2 ${
                documentSlots.length === 2 ? "sm:grid-cols-2" : "sm:grid-cols-3"
              }`}
            >
              {documentSlots.map((slot) => {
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
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img
                          src={url}
                          alt={slot.label}
                          className="w-full h-full object-cover group-hover:scale-105 transition-transform"
                        />
                      </button>
                    ) : (
                      <div className="w-24 h-16 rounded-xl border border-dashed border-dark-borderLight flex items-center justify-center text-[10px] text-slate-500 text-center px-1">
                        {request.files_purged
                          ? "Deleted / Purged"
                          : slot.key === "id_back_url"
                            ? "Optional (none)"
                            : "Not uploaded"}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          );
        })()}
      </div>

      <IdPhotoModal
        isOpen={activeImageSrc !== null}
        onClose={() => setActiveImageSrc(null)}
        imageSrc={activeImageSrc ?? undefined}
      />
    </div>
  );
}

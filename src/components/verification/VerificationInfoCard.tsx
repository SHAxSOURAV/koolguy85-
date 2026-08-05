"use client";

import React, { useState } from "react";
import Image from "next/image";
import StatusBadge from "@/components/common/StatusBadge";
import IdPhotoModal from "@/components/verification/IdPhotoModal";
import { UserStatus } from "@/types";

interface VerificationInfoCardProps {
  status?: UserStatus;
  identificationType?: string;
}

export default function VerificationInfoCard({
  status = "Pending",
  identificationType = "Roberts Junior",
}: VerificationInfoCardProps) {
  const [modalOpen, setModalOpen] = useState(false);
  const [activeImageSrc, setActiveImageSrc] = useState("/images/nidfront.png");

  const handleOpenPhoto = (imageSrc: string) => {
    setActiveImageSrc(imageSrc);
    setModalOpen(true);
  };

  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none ">
      <div className="bg-[#021424] px-5 py-3 border-b border-dark-border/60">
        <h3 className="text-sm font-bold text-white">Verification Information</h3>
      </div>
      <div className="p-5 space-y-5 text-xs">
        <div className="grid grid-cols-2 gap-4">
          <div>
            <span className="text-slate-400 block mb-1">Identification Type</span>
            <span className="font-semibold text-white">{identificationType}</span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1">Verification Status</span>
            <StatusBadge status={status} />
          </div>
        </div>

        <div className="grid grid-cols-2 gap-4 pt-2">
          <div>
            <span className="text-slate-400 block mb-2">Upload ID (Front)</span>
            <button
              onClick={() => handleOpenPhoto("/images/nidfront.png")}
              className="w-24 h-16 rounded-xl border border-dark-borderLight hover:border-primary-lime transition-all overflow-hidden relative group cursor-pointer block"
            >
              <Image
                src="/images/nidfront.png"
                alt="ID Front"
                fill
                className="object-cover rounded-xl group-hover:scale-105 transition-transform"
              />
            </button>
          </div>

          <div>
            <span className="text-slate-400 block mb-2">Upload ID (Back)</span>
            <button
              onClick={() => handleOpenPhoto("/images/nidback.png")}
              className="w-24 h-16 rounded-xl border border-dark-borderLight hover:border-primary-lime transition-all overflow-hidden relative group cursor-pointer block"
            >
              <Image
                src="/images/nidback.png"
                alt="ID Back"
                fill
                className="object-cover rounded-xl group-hover:scale-105 transition-transform"
              />
            </button>
          </div>
        </div>
      </div>

      <IdPhotoModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        imageSrc={activeImageSrc}
      />
    </div>
  );
}

"use client";

import React, { useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { useRouter } from "next/navigation";
import CustomButton from "@/components/common/CustomButton";
import IdPhotoModal from "@/components/verification/IdPhotoModal";
import { WarningToaster } from "@/components/toaster";
import { MOCK_ADVERTISEMENTS } from "@/constants/mockData";

export default function AdvertisementDetailPage({ params }: { params: { id: string } }) {
  const router = useRouter();
  const ad = MOCK_ADVERTISEMENTS.find((a) => a.id === params.id) || MOCK_ADVERTISEMENTS[0];
  const [modalOpen, setModalOpen] = useState(false);
  const [toasterOpen, setToasterOpen] = useState(false);

  const handleDelete = () => {
    setToasterOpen(true);
  };

  return (
    <div className="space-y-6 ">
      <button
        onClick={() => router.back()}
        className="flex items-center gap-2 text-xl font-bold text-white hover:text-primary-lime transition-colors mb-2"
      >
        <span className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity">
          <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
        </span>
        <span>Advertisement</span>
      </button>

      <div className="space-y-6 w-full">
        <button
          onClick={() => setModalOpen(true)}
          className="w-56 h-36 rounded-2xl border border-dark-borderLight overflow-hidden relative block hover:border-primary-lime transition-all cursor-pointer bg-[#021424]"
        >
          <Image
            src={ad.bannerUrl}
            alt="Advertisement Banner"
            fill
            className="object-cover rounded-2xl"
          />
        </button>

        <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
          <div className="bg-[#021424] px-6 py-3.5 border-b border-dark-border/60">
            <h3 className="text-base font-bold text-white">Advertisement Details</h3>
          </div>
          <div className="p-6 grid grid-cols-1 sm:grid-cols-2 gap-y-6 gap-x-12 text-xs">
            <div>
              <span className="text-slate-400 block mb-1">Advertisement Redirect URL</span>
              <a href={ad.redirectUrl} target="_blank" rel="noreferrer" className="font-semibold text-white underline hover:text-primary-lime">
                {ad.redirectUrl}
              </a>
            </div>
            <div>
              <span className="text-slate-400 block mb-1">Created On</span>
              <span className="font-semibold text-white">{ad.createdOn}</span>
            </div>
            <div>
              <span className="text-slate-400 block mb-1">Start Date</span>
              <span className="font-semibold text-white">{ad.startDate}</span>
            </div>
            <div>
              <span className="text-slate-400 block mb-1">End Date</span>
              <span className="font-semibold text-white">{ad.endDate}</span>
            </div>
            <div>
              <span className="text-slate-400 block mb-1">Status</span>
              <span className="px-3 py-1 rounded-full text-xs font-semibold bg-[#2a2408] text-[#eab308] border border-[#eab308]/30">
                {ad.status === "Scheduled" ? "To Do" : ad.status}
              </span>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-4 pt-2">
          <Link href={`/advertisement/edit/${ad.id}`}>
            <CustomButton title="Update" variant="primary" className="!py-3.5 !px-8 font-bold !rounded-2xl" />
          </Link>
          <CustomButton title="Delete" function={handleDelete} variant="danger" className="!py-3.5 !px-8 font-bold !rounded-2xl" />
        </div>
      </div>

      <IdPhotoModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        imageSrc={ad.bannerUrl}
      />

      <WarningToaster
        isOpen={toasterOpen}
        onClose={() => setToasterOpen(false)}
        onConfirm={() => {
          setToasterOpen(false);
          router.push("/advertisement");
        }}
        title="Delete Advertisement !"
        message="Are you sure you want to delete this advertisement? This action is permanent and cannot be undone."
      />
    </div>
  );
}

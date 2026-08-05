"use client";

import React, { useState } from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import CustomButton from "@/components/common/CustomButton";
import { WarningToaster } from "@/components/toaster";
import { MOCK_HELP_SUPPORT_TICKETS } from "@/constants/mockData";

export default function HelpSupportDetailPage({ params }: { params: { id: string } }) {
  const router = useRouter();
  const ticket = MOCK_HELP_SUPPORT_TICKETS.find((t) => t.id === params.id) || MOCK_HELP_SUPPORT_TICKETS[0];
  const [status, setStatus] = useState<"To Do" | "Resolved">(ticket.status);
  const [toasterOpen, setToasterOpen] = useState(false);

  const handleConfirmResolve = () => {
    setStatus("Resolved");
    setToasterOpen(false);
  };

  return (
    <div className="space-y-6">
      <button
        onClick={() => router.back()}
        className="flex items-center gap-2 text-xl font-bold text-white hover:text-primary-lime transition-colors mb-2"
      >
        <span className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity">
          <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
        </span>
        <span>Help & support</span>
      </button>

      <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
        <div className="bg-[#021424] px-6 py-4 border-b border-dark-border/60">
          <h3 className="text-base font-bold text-white">Help & support Details</h3>
        </div>
        <div className="p-6 space-y-6 text-xs">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-y-6 gap-x-12">
            <div>
              <span className="text-slate-400 block mb-1">Name</span>
              <span className="font-semibold text-white">{ticket.name}</span>
            </div>
            <div>
              <span className="text-slate-400 block mb-1">Email</span>
              <span className="font-semibold text-white">{ticket.email}</span>
            </div>
            <div>
              <span className="text-slate-400 block mb-1">Contact Reason</span>
              <span className="font-semibold text-white">{ticket.contactReason}</span>
            </div>
            <div>
              <span className="text-slate-400 block mb-1">Submitted On</span>
              <span className="font-semibold text-white">{ticket.submittedOn}</span>
            </div>
          </div>

          <div>
            <span className="text-slate-400 block mb-1">Status</span>
            {status === "Resolved" ? (
              <span className="px-3 py-1 rounded-full text-xs font-semibold bg-[#062e19] text-[#2ce67a] border border-[#2ce67a]/30 inline-block">
                Resolved
              </span>
            ) : (
              <span className="px-3 py-1 rounded-full text-xs font-semibold bg-[#2a2408] text-[#eab308] border border-[#eab308]/30 inline-block">
                To Do
              </span>
            )}
          </div>

          <div>
            <span className="text-slate-400 block mb-1">Message</span>
            <p className="text-slate-300 leading-relaxed max-w-3xl">
              {ticket.message}
            </p>
          </div>
        </div>
      </div>

      <div className="pt-2">
        {status === "Resolved" ? (
          <button
            disabled
            className="px-6 py-3 rounded-2xl bg-[#0c4728]/70 border border-[#16693d] text-[#2ce67a] font-bold text-xs flex items-center gap-2 cursor-default"
          >
            <span>✓</span> Solved
          </button>
        ) : (
          <CustomButton
            title="Mark as Solved"
            function={() => setToasterOpen(true)}
            variant="primary"
            className="!py-3.5 !px-8 font-bold !rounded-2xl"
          />
        )}
      </div>

      <WarningToaster
        isOpen={toasterOpen}
        onClose={() => setToasterOpen(false)}
        onConfirm={handleConfirmResolve}
        title="Mark as Resolved !"
        message="Are you sure you want to mark this support ticket as resolved? The user will be notified that their issue has been resolved."
      />
    </div>
  );
}

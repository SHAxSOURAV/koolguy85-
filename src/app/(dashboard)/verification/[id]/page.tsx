"use client";

import React, { useState } from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import CustomButton from "@/components/common/CustomButton";
import VerificationUserCard from "@/components/verification/VerificationUserCard";
import VerificationInfoCard from "@/components/verification/VerificationInfoCard";
import { WarningToaster } from "@/components/toaster";
import { UserStatus } from "@/types";
import { MOCK_VERIFICATIONS } from "@/constants/mockData";

export default function VerificationDetailPage({ params }: { params: { id: string } }) {
  const router = useRouter();
  const foundUser = MOCK_VERIFICATIONS.find((u) => u.id === params.id) || MOCK_VERIFICATIONS[0];

  const [verificationStatus, setVerificationStatus] = useState<UserStatus>(foundUser.status);
  const [pendingAction, setPendingAction] = useState<"Approve" | "Reject" | null>(null);
  const [toasterOpen, setToasterOpen] = useState(false);

  const handleOpenApprove = () => {
    setPendingAction("Approve");
    setToasterOpen(true);
  };

  const handleOpenReject = () => {
    setPendingAction("Reject");
    setToasterOpen(true);
  };

  const handleConfirmAction = () => {
    if (pendingAction === "Approve") {
      setVerificationStatus("Approved");
    } else if (pendingAction === "Reject") {
      setVerificationStatus("Rejected");
    }
    setToasterOpen(false);
  };

  const currentUser = {
    ...foundUser,
    status: verificationStatus,
  };

  return (
    <div className="space-y-6">
      <button
        onClick={() => router.back()}
        className="flex items-center gap-2 text-xl font-bold text-white hover:text-primary-lime transition-colors  mb-2"
      >
        <span className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity">
          <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
        </span>
        <span>Verification</span>
      </button>

      <div className="space-y-6 w-full ">
        <div className="w-20 h-20 sm:w-24 sm:h-24 rounded-[28px] bg-[#09263e] border border-[#11426b] flex items-center justify-center shadow-xl overflow-hidden relative">
          <Image src="/images/profile.png" alt={currentUser.name} fill className="object-cover rounded-[28px]" />
        </div>

        <VerificationUserCard user={currentUser} />

        <div className="w-20 h-20 sm:w-24 sm:h-24 rounded-[28px] bg-[#09263e] border border-[#11426b] flex items-center justify-center shadow-xl overflow-hidden relative">
          <Image src="/images/profile2.png" alt={currentUser.name} fill className="object-cover rounded-[28px]" />
        </div>

        <VerificationInfoCard status={verificationStatus} identificationType={currentUser.name} />

        <div className="flex items-center gap-4 pt-4">
          {verificationStatus === "Pending" ? (
            <>
              <CustomButton
                title="Approve Verification"
                function={handleOpenApprove}
                variant="primary"
                icon={<span className="font-extrabold text-dark-main">✓</span>}
                className="!py-3.5 !px-8 font-bold !rounded-2xl"
              />
              <CustomButton
                title="Reject Verification"
                function={handleOpenReject}
                variant="danger"
                icon={<span className="font-extrabold">🚫</span>}
                className="!py-3.5 !px-8 font-bold !rounded-2xl"
              />
            </>
          ) : verificationStatus === "Approved" || verificationStatus === "Active" ? (
            <CustomButton
              title="Reject Verification"
              function={handleOpenReject}
              variant="danger"
              icon={<span className="font-extrabold">🚫</span>}
              className="!py-3.5 !px-8 font-bold !rounded-2xl"
            />
          ) : (
            <CustomButton
              title="Approve Verification"
              function={handleOpenApprove}
              variant="primary"
              icon={<span className="font-extrabold text-dark-main">✓</span>}
              className="!py-3.5 !px-8 font-bold !rounded-2xl"
            />
          )}
        </div>
      </div>

      <WarningToaster
        isOpen={toasterOpen}
        onClose={() => setToasterOpen(false)}
        onConfirm={handleConfirmAction}
        title={pendingAction === "Approve" ? "Approve Verification !" : "Reject Verification !"}
        message={
          pendingAction === "Approve"
            ? `Are you sure you want to approve verification for ${currentUser.name}?`
            : `Are you sure you want to reject verification for ${currentUser.name}?`
        }
      />
    </div>
  );
}

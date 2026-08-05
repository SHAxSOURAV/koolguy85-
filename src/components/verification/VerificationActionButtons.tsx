"use client";

import React from "react";
import CustomButton from "@/components/common/CustomButton";
import { UserDetailIcon, CheckIcon, CrossIcon } from "@/components/icons/ActionIcons";

interface VerificationActionButtonsProps {
  userId: string;
  onApprove?: (id: string) => void;
  onReject?: (id: string) => void;
}

export default function VerificationActionButtons({
  userId,
  onApprove,
  onReject,
}: VerificationActionButtonsProps) {
  return (
    <div className="flex items-center justify-end gap-2">
      <CustomButton
        title=""
        href={`/verification/${userId}`}
        variant="secondary"
        icon={<UserDetailIcon className="w-4 h-4 text-[#2ce67a]" />}
        className="!p-2.5 !rounded-xl border-[#16693d] bg-[#0c4728]/50 hover:bg-[#0c4728]"
      />
      <CustomButton
        title=""
        function={() => onApprove?.(userId)}
        variant="secondary"
        icon={<CheckIcon className="w-4 h-4 text-[#2ce67a]" />}
        className="!p-2.5 !rounded-xl border-[#16693d] bg-[#0c4728]/50 hover:bg-[#0c4728]"
      />
      <CustomButton
        title=""
        function={() => onReject?.(userId)}
        variant="danger"
        icon={<CrossIcon className="w-4 h-4 text-[#ff5252]" />}
        className="!p-2.5 !rounded-xl border-[#8a2424] bg-[#571818]/50 hover:bg-[#571818]"
      />
    </div>
  );
}

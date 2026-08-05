"use client";

import React from "react";
import CustomButton from "@/components/common/CustomButton";
import Image from "next/image";

interface UserActionButtonsProps {
  userId: string;
  onBlock?: (id: string) => void;
}

export default function UserActionButtons({
  userId,
  onBlock,
}: UserActionButtonsProps) {
  return (
    <div className="flex items-center justify-end gap-2">
      <CustomButton
        title=""
        href={`/users/${userId}`}
        variant="secondary"
        icon={<Image src="/user-view.svg" alt="View User" width={16} height={16} className="w-4 h-4" />}
        className="!p-2.5 !rounded-xl border-[#16693d] bg-[#0c4728]/50 hover:bg-[#0c4728]"
      />
      <CustomButton
        title=""
        function={() => onBlock?.(userId)}
        variant="danger"
        icon={<Image src="/disabled.svg" alt="Block User" width={16} height={16} className="w-4 h-4" />}
        className="!p-2.5 !rounded-xl border-[#8a2424] bg-[#571818]/50 hover:bg-[#571818]"
      />
    </div>
  );
}

"use client";

import React from "react";
import Image from "next/image";
import CustomButton from "@/components/common/CustomButton";

interface AdvertisementActionButtonsProps {
  advertisementId: string;
  disabled?: boolean;
  onDelete?: (id: string) => void;
}

export default function AdvertisementActionButtons({
  advertisementId,
  disabled = false,
  onDelete,
}: AdvertisementActionButtonsProps) {
  return (
    <div className="flex items-center justify-end gap-2">
      <CustomButton title="" href={`/advertisement/${advertisementId}`} variant="secondary"
        icon={<Image src="/eye.svg" alt="View Advertisement" width={16} height={16} className="h-4 w-4" />}
        className="table-eye-action !p-2.5" />
      <CustomButton title="" href={`/advertisement/edit/${advertisementId}`} variant="secondary"
        icon={<Image src="/edit.svg" alt="Edit Advertisement" width={16} height={16} className="h-4 w-4" />}
        className="!p-2.5 !rounded-xl border-[#0d4773] bg-[#082a44] hover:bg-[#0b3658]" />
      <CustomButton title="" function={() => onDelete?.(advertisementId)} variant="danger" disabled={disabled}
        icon={<Image src="/delete.svg" alt="Delete Advertisement" width={16} height={16} className="h-4 w-4" />}
        className="!p-2.5 !rounded-xl border-[#8a2424] bg-[#571818]/50 hover:bg-[#571818]" />
    </div>
  );
}

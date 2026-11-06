"use client";

import React from "react";
import Image from "next/image";
import { Tooltip } from "antd";
import CustomButton from "@/components/common/CustomButton";

interface VerificationActionButtonsProps {
  verificationId: string;
  /** Approve/reject only make sense while the request is still awaiting review. */
  canReview?: boolean;
  isHidden?: boolean;
  disabled?: boolean;
  isNidPurged?: boolean;
  onApprove?: (id: string) => void;
  onReject?: (id: string) => void;
  onToggleHidden?: (id: string) => void;
  onDeleteNid?: (id: string) => void;
}

export default function VerificationActionButtons({
  verificationId,
  canReview = true,
  isHidden = false,
  disabled = false,
  isNidPurged = false,
  onApprove,
  onReject,
  onToggleHidden,
  onDeleteNid,
}: VerificationActionButtonsProps) {
  return (
    <div className="flex items-center justify-end gap-2">
      <Tooltip title="View request">
        <span>
          <CustomButton
            title=""
            href={`/verification/${verificationId}`}
            variant="secondary"
            icon={<Image src="/eye.svg" alt="View request" width={16} height={16} className="w-4 h-4" />}
            className="table-eye-action !p-2.5"
          />
        </span>
      </Tooltip>

      {onApprove && canReview && (
        <Tooltip title="Approve verification">
          <span>
            <CustomButton
              title=""
              function={() => onApprove(verificationId)}
              variant="secondary"
              disabled={disabled}
              icon={<Image src="/correct.svg" alt="Approve" width={16} height={16} className="w-4 h-4" />}
              className="!p-2.5 !rounded-xl border-[#16693d] bg-[#0c4728]/50 hover:bg-[#0c4728]"
            />
          </span>
        </Tooltip>
      )}

      {onReject && canReview && (
        <Tooltip title="Reject verification">
          <span>
            <CustomButton
              title=""
              function={() => onReject(verificationId)}
              variant="danger"
              disabled={disabled}
              icon={<Image src="/disabled.svg" alt="Reject" width={16} height={16} className="w-4 h-4" />}
              className="!p-2.5 !rounded-xl border-[#8a2424] bg-[#571818]/50 hover:bg-[#571818]"
            />
          </span>
        </Tooltip>
      )}

      {onDeleteNid && (
        <Tooltip title={isNidPurged ? "NID files already deleted" : "Delete NID / Document Files"}>
          <span>
            <CustomButton
              title=""
              function={() => onDeleteNid(verificationId)}
              variant="danger"
              disabled={disabled || isNidPurged}
              icon={<Image src="/delete.svg" alt="Delete NID" width={16} height={16} className="w-4 h-4" />}
              className="!p-2.5 !rounded-xl border-[#8a2424] bg-[#571818]/50 hover:bg-[#571818] disabled:opacity-30 disabled:pointer-events-none"
            />
          </span>
        </Tooltip>
      )}

      {onToggleHidden && (
        <Tooltip title={isHidden ? "Restore to review queue" : "Hide from review queue"}>
          <span>
            <CustomButton
              title=""
              function={() => onToggleHidden(verificationId)}
              variant="secondary"
              disabled={disabled}
              icon={
                <span className="text-base leading-none" aria-hidden>
                  {isHidden ? "◍" : "◌"}
                </span>
              }
              className="!p-2.5 !rounded-xl"
            />
          </span>
        </Tooltip>
      )}
    </div>
  );
}

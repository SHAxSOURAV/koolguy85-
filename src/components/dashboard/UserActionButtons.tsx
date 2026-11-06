"use client";

import React from "react";
import Image from "next/image";
import { Tooltip } from "antd";
import CustomButton from "@/components/common/CustomButton";

interface UserActionButtonsProps {
  userId: string;
  isBlocked?: boolean;
  isHidden?: boolean;
  disabled?: boolean;
  onBlock?: (id: string) => void;
  onToggleHidden?: (id: string) => void;
}

export default function UserActionButtons({
  userId,
  isBlocked = false,
  isHidden = false,
  disabled = false,
  onBlock,
  onToggleHidden,
}: UserActionButtonsProps) {
  return (
    <div className="flex items-center justify-end gap-2">
      <Tooltip title="View user">
        <span>
          <CustomButton
            title=""
            href={`/users/${userId}`}
            variant="secondary"
            icon={<Image src="/eye.svg" alt="View User" width={16} height={16} className="w-4 h-4" />}
            className="table-eye-action !p-2.5"
          />
        </span>
      </Tooltip>

      {onToggleHidden && (
        <Tooltip title={isHidden ? "Unhide from dashboard" : "Hide from dashboard"}>
          <span>
            <CustomButton
              title=""
              function={() => onToggleHidden(userId)}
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

      {onBlock && (
        <Tooltip title={isBlocked ? "Unblock user" : "Block user"}>
          <span>
            <CustomButton
              title=""
              function={() => onBlock(userId)}
              variant="danger"
              disabled={disabled}
              icon={
                <Image
                  src={isBlocked ? "/unblock-user.svg" : "/disabled.svg"}
                  alt={isBlocked ? "Unblock User" : "Block User"}
                  width={16}
                  height={16}
                  className="w-4 h-4"
                />
              }
              className="!p-2.5 !rounded-xl border-[#8a2424] bg-[#571818]/50 hover:bg-[#571818]"
            />
          </span>
        </Tooltip>
      )}
    </div>
  );
}

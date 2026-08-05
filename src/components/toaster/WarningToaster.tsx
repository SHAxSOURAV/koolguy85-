"use client";

import React from "react";
import { Modal } from "antd";
import CustomButton from "@/components/common/CustomButton";

export interface WarningToasterProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: () => void;
  title: string;
  message: string;
  confirmText?: string;
  cancelText?: string;
  loading?: boolean;
}

export default function WarningToaster({
  isOpen,
  onClose,
  onConfirm,
  title,
  message,
  confirmText = "Confirm",
  cancelText = "Cancel",
  loading = false,
}: WarningToasterProps) {
  return (
    <Modal
      open={isOpen}
      onCancel={onClose}
      footer={null}
      centered
      closable={false}
      width={420}
      className="warning-toaster-modal"
    >
      <div className="bg-[#041c2e] border border-dark-borderLight rounded-2xl p-6 text-center  shadow-none">
        <div className="w-12 h-12 rounded-xl bg-[#3d161a] border border-[#7a2228] flex items-center justify-center mx-auto mb-4 text-[#ff5252]">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
            <circle cx="12" cy="12" r="10" />
            <line x1="12" y1="8" x2="12" y2="12" />
            <line x1="12" y1="16" x2="12.01" y2="16" />
          </svg>
        </div>

        <h3 className="text-xl font-bold text-white tracking-wide mb-2">
          {title}
        </h3>
        <p className="text-xs text-slate-300 leading-relaxed mb-6 px-2">
          {message}
        </p>

        <div className="flex items-center gap-3">
          <CustomButton
            title={cancelText}
            function={onClose}
            variant="danger"
            fullWidth
            className="!py-3 !rounded-xl !bg-[#1c1216] !border-[#69242d] !text-[#ff5252]"
          />
          <CustomButton
            title={confirmText}
            function={onConfirm}
            variant="primary"
            loading={loading}
            fullWidth
            className="!py-3 !rounded-xl font-bold"
          />
        </div>
      </div>
    </Modal>
  );
}

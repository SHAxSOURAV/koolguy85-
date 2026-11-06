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
  /** Renders an optional free-text reason captured alongside the confirmation. */
  withReason?: boolean;
  reasonValue?: string;
  onReasonChange?: (value: string) => void;
  reasonLabel?: string;
  reasonPlaceholder?: string;
  /** Blocks confirming until a reason is typed. */
  reasonRequired?: boolean;
  /** Extra controls rendered above the reason field (e.g. a duration picker). */
  children?: React.ReactNode;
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
  withReason = false,
  reasonValue = "",
  onReasonChange,
  reasonLabel = "Reason",
  reasonPlaceholder = "Add a short reason (optional)",
  reasonRequired = false,
  children,
}: WarningToasterProps) {
  const isConfirmDisabled = withReason && reasonRequired && !reasonValue.trim();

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

        {children}

        {withReason && (
          <div className="mb-5 text-left">
            <label className="mb-2 block text-xs font-semibold text-slate-300">
              {reasonLabel}
            </label>
            <textarea
              value={reasonValue}
              onChange={(event) => onReasonChange?.(event.target.value)}
              placeholder={reasonPlaceholder}
              rows={3}
              className="w-full resize-none rounded-xl border border-[#0a3452] bg-[#021424] px-4 py-3 text-xs text-white placeholder-slate-500 outline-none focus:border-primary-lime"
            />
          </div>
        )}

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
            disabled={isConfirmDisabled}
            fullWidth
            className="!py-3 !rounded-xl font-bold"
          />
        </div>
      </div>
    </Modal>
  );
}

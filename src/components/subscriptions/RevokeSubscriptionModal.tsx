"use client";

import React, { useState } from "react";
import { Modal, App } from "antd";
import CustomButton from "@/components/common/CustomButton";
import { useRevokeSubscriptionMutation } from "@/redux/features/subscription/subscriptionApi";
import { getApiErrorMessage } from "@/utils/apiError";
import type { AdminSubscriptionUserItem } from "@/types/subscription";

interface RevokeSubscriptionModalProps {
  isOpen: boolean;
  onClose: () => void;
  user: AdminSubscriptionUserItem | null;
}

export default function RevokeSubscriptionModal({
  isOpen,
  onClose,
  user,
}: RevokeSubscriptionModalProps) {
  const { message } = App.useApp();
  const [revokeSubscription, { isLoading }] = useRevokeSubscriptionMutation();
  const [reason, setReason] = useState("");

  const handleRevoke = async () => {
    if (!user) return;

    try {
      await revokeSubscription({
        user_id: user.user_id,
        reason: reason.trim() || undefined,
      }).unwrap();

      message.success(`Subscription access revoked for ${user.email}.`);
      setReason("");
      onClose();
    } catch (error) {
      message.error(getApiErrorMessage(error, "Failed to revoke subscription access."));
    }
  };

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
      <div className="bg-[#041c2e] border border-dark-borderLight rounded-2xl p-6 text-center shadow-none">
        {/* Warning Icon */}
        <div className="w-12 h-12 rounded-xl bg-[#3d161a] border border-[#7a2228] flex items-center justify-center mx-auto mb-4 text-[#ff5252]">
          <svg className="w-6 h-6" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
            <circle cx="12" cy="12" r="10" />
            <line x1="12" y1="8" x2="12" y2="12" />
            <line x1="12" y1="16" x2="12.01" y2="16" />
          </svg>
        </div>

        <h3 className="text-xl font-bold text-white tracking-wide mb-2">
          Revoke Subscription !
        </h3>
        <p className="text-xs text-slate-300 leading-relaxed mb-5 px-2">
          Are you sure you want to revoke subscription access for{" "}
          <span className="text-white font-semibold">{user?.email}</span>? This will immediately activate the paywall and restrict app features.
        </p>

        <div className="bg-[#021424] border border-[#0a3452] rounded-xl p-3.5 text-left mb-5 text-xs space-y-1.5">
          <div className="flex justify-between">
            <span className="text-slate-400">Current Status:</span>
            <span className="text-[#38bdf8] font-semibold capitalize">{user?.subscription_status}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-400">Effect:</span>
            <span className="text-[#ff5252] font-semibold">Immediate 403 Paywall Block</span>
          </div>
        </div>

        {/* Reason field */}
        <div className="mb-5 text-left">
          <label className="mb-2 block text-xs font-semibold text-slate-300">
            Reason (Optional)
          </label>
          <textarea
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="e.g. Chargeback, Terms violation, or requested cancellation"
            rows={2}
            className="w-full resize-none rounded-xl border border-[#0a3452] bg-[#021424] px-4 py-3 text-xs text-white placeholder-slate-500 outline-none focus:border-primary-lime"
          />
        </div>

        {/* Buttons */}
        <div className="flex items-center gap-3">
          <CustomButton
            title="Cancel"
            function={onClose}
            variant="secondary"
            fullWidth
            className="!py-3 !rounded-xl"
          />
          <CustomButton
            title="Confirm Revocation"
            function={handleRevoke}
            variant="danger"
            loading={isLoading}
            fullWidth
            className="!py-3 !rounded-xl !bg-[#571818] !border-[#8a2424] !text-[#ff5252] font-bold hover:bg-[#6e1e1e]"
          />
        </div>
      </div>
    </Modal>
  );
}

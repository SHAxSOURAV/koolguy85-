"use client";

import React from "react";
import { Modal } from "antd";
import { useGetUserSubscriptionHistoryQuery } from "@/redux/features/subscription/subscriptionApi";
import { formatDateTime, timeAgo } from "@/utils/datetime";
import { EmptyState, ErrorState, SkeletonBlock } from "@/components/common/QueryStateView";
import CustomButton from "@/components/common/CustomButton";
import { getApiErrorMessage } from "@/utils/apiError";
import type { AdminSubscriptionUserItem } from "@/types/subscription";

interface SubscriptionHistoryModalProps {
  isOpen: boolean;
  onClose: () => void;
  user: AdminSubscriptionUserItem | null;
}

export default function SubscriptionHistoryModal({
  isOpen,
  onClose,
  user,
}: SubscriptionHistoryModalProps) {
  const userId = user?.user_id ?? "";
  const { data: history, isLoading, isError, error, refetch } = useGetUserSubscriptionHistoryQuery(
    userId,
    { skip: !isOpen || !userId }
  );

  return (
    <Modal
      open={isOpen}
      onCancel={onClose}
      footer={null}
      centered
      closable={false}
      width={540}
      className="warning-toaster-modal"
    >
      <div className="bg-[#041c2e] border border-dark-borderLight rounded-2xl p-6 shadow-none text-slate-200 max-h-[85vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between pb-4 border-b border-dark-border/40 mb-4 shrink-0">
          <div>
            <h3 className="text-lg font-bold text-white tracking-wide">
              Subscription Audit Logs
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Account: <span className="text-[#38bdf8] font-medium">{user?.email}</span>
            </p>
          </div>
          <button
            onClick={onClose}
            className="w-8 h-8 rounded-full bg-[#021424] border border-[#0a3452] flex items-center justify-center text-slate-400 hover:text-white transition-colors"
          >
            ✕
          </button>
        </div>

        {/* Content Body */}
        <div className="overflow-y-auto space-y-3 pr-1">
          {isLoading && (
            <div className="space-y-3 py-2">
              {[1, 2, 3].map((i) => (
                <SkeletonBlock key={i} className="h-16 !rounded-xl" />
              ))}
            </div>
          )}

          {isError && (
            <ErrorState
              message={getApiErrorMessage(error, "Could not load subscription audit history.")}
              onRetry={refetch}
              className="!border-[#7a2228] !bg-[#3d161a]/30 !rounded-xl"
            />
          )}

          {!isLoading && !isError && (!history || history.length === 0) && (
            <EmptyState
              message="No subscription events or webhook transitions logged for this user."
              className="!border-[#0a3452] !bg-[#021424] !rounded-xl"
            />
          )}

          {!isLoading &&
            !isError &&
            history &&
            history.length > 0 &&
            history.map((event) => {
              const isActive = event.is_active;
              const sourceLabel =
                event.source === "revenuecat_webhook"
                  ? "RevenueCat Webhook"
                  : event.source === "admin_manual_grant"
                  ? "Admin Manual Grant"
                  : event.source === "admin_manual_revoke"
                  ? "Admin Manual Revoke"
                  : event.source;

              return (
                <div
                  key={event.id}
                  className="bg-[#021424] border border-[#0a3452] rounded-xl p-3.5 flex flex-col gap-2 transition-colors hover:border-slate-500/40 text-xs"
                >
                  <div className="flex items-center justify-between flex-wrap gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-white">{sourceLabel}</span>
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          isActive
                            ? "bg-[#0c4728]/80 text-[#2ce67a] border border-[#16693d]"
                            : "bg-[#3d161a]/80 text-[#ff5252] border border-[#7a2228]"
                        }`}
                      >
                        {isActive ? "ACTIVE" : "INACTIVE"}
                      </span>
                    </div>
                    <span className="text-[11px] text-slate-400">
                      {formatDateTime(event.created_at)} ({timeAgo(event.created_at)})
                    </span>
                  </div>

                  {/* Transition */}
                  <div className="flex items-center gap-2 text-xs text-slate-300">
                    <span className="text-slate-400">Status Change:</span>
                    <span className="font-mono text-slate-400">
                      {event.previous_status || "none"}
                    </span>
                    <span className="text-[#38bdf8]">→</span>
                    <span className="font-mono font-semibold text-white">
                      {event.new_status}
                    </span>
                    {event.tier && (
                      <span className="text-slate-400">({event.tier})</span>
                    )}
                  </div>

                  {/* Expiration & Reason */}
                  <div className="flex items-center justify-between text-[11px] text-slate-400 flex-wrap gap-1 border-t border-dark-border/40 pt-2 mt-0.5">
                    {event.expires_at ? (
                      <span>Expires: {formatDateTime(event.expires_at)}</span>
                    ) : (
                      <span>No expiry (Lifetime or None)</span>
                    )}
                    {event.reason && (
                      <span className="text-[#eab308] italic truncate max-w-xs">
                        &quot;{event.reason}&quot;
                      </span>
                    )}
                  </div>
                </div>
              );
            })}
        </div>

        {/* Footer */}
        <div className="pt-4 mt-4 border-t border-dark-border/40 flex justify-end shrink-0">
          <CustomButton
            title="Close"
            function={onClose}
            variant="secondary"
            className="!py-2 !px-6 !rounded-xl text-xs"
          />
        </div>
      </div>
    </Modal>
  );
}

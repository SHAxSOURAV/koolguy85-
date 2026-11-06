"use client";

import React, { useEffect, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { App } from "antd";
import CustomButton from "@/components/common/CustomButton";
import SupportStatusBadge from "@/components/cms/SupportStatusBadge";
import { ErrorState, SkeletonBlock } from "@/components/common/QueryStateView";
import { WarningToaster } from "@/components/toaster";
import {
  useGetSupportTicketsQuery,
  useReplySupportTicketMutation,
} from "@/redux/features/cms/cmsApi";
import { getApiErrorMessage } from "@/utils/apiError";
import { formatDateTime } from "@/utils/datetime";

/**
 * The API exposes no GET /support-tickets/{id}, so the detail is selected out of
 * the list cache. One page of 100 covers the ticket volume this screen sees.
 */
const LOOKUP_QUERY = { page: 1, size: 100 } as const;

export default function HelpSupportDetailPage() {
  const router = useRouter();
  const params = useParams<{ id: string }>();
  const ticketId = params?.id ?? "";
  const { message } = App.useApp();

  const [reply, setReply] = useState("");
  const [replyError, setReplyError] = useState<string | null>(null);
  const [toasterOpen, setToasterOpen] = useState(false);

  const { ticket, isLoading, isError, error, refetch } = useGetSupportTicketsQuery(LOOKUP_QUERY, {
    selectFromResult: (result) => ({
      ...result,
      ticket: result.data?.items.find((item) => item.id === ticketId),
    }),
  });

  const [replyToTicket, { isLoading: isReplying }] = useReplySupportTicketMutation();

  // Prefill with any reply already on record so edits start from the real text.
  useEffect(() => {
    if (ticket?.admin_reply) setReply(ticket.admin_reply);
  }, [ticket?.admin_reply]);

  const isResolved = ticket?.status?.toLowerCase() === "resolved";

  const handleOpenConfirm = () => {
    setReplyError(null);
    if (!reply.trim()) {
      setReplyError("Please write a reply before resolving this ticket.");
      return;
    }
    setToasterOpen(true);
  };

  const handleConfirmResolve = async () => {
    if (!ticket) return;
    setToasterOpen(false);
    try {
      await replyToTicket({
        ticketId: ticket.id,
        admin_reply: reply.trim(),
        status: "resolved",
      }).unwrap();
      message.success("Reply sent and ticket marked as resolved.");
    } catch (err) {
      setReplyError(getApiErrorMessage(err, "Could not send the reply."));
    }
  };

  const backButton = (
    <button
      onClick={() => router.back()}
      className="flex items-center gap-2 text-xl font-bold text-white hover:text-primary-lime transition-colors mb-2"
    >
      <span className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity">
        <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
      </span>
      <span>Help &amp; support</span>
    </button>
  );

  if (isLoading) {
    return (
      <div className="space-y-6">
        {backButton}
        <SkeletonBlock className="h-72 !rounded-2xl" />
        <SkeletonBlock className="h-40 !rounded-2xl" />
      </div>
    );
  }

  if (isError || !ticket) {
    return (
      <div className="space-y-6">
        {backButton}
        <ErrorState
          message={
            isError
              ? getApiErrorMessage(error, "Could not load support tickets.")
              : "This ticket could not be found. It may have been removed."
          }
          onRetry={refetch}
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {backButton}

      <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
        <div className="bg-[#021424] px-6 py-4 border-b border-dark-border/60">
          <h3 className="text-base font-bold text-white">Help &amp; support Details</h3>
        </div>
        <div className="p-6 space-y-6 text-xs">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-y-6 gap-x-12">
            <div>
              <span className="text-slate-400 block mb-1">Contact Reason</span>
              <span className="font-semibold text-white">
                {ticket.reason_for_contact || "—"}
              </span>
            </div>
            <div>
              <span className="text-slate-400 block mb-1">Submitted On</span>
              <span className="font-semibold text-white">{formatDateTime(ticket.created_at)}</span>
            </div>
            <div>
              <span className="text-slate-400 block mb-1">Status</span>
              <SupportStatusBadge status={ticket.status} />
            </div>
            <div>
              <span className="text-slate-400 block mb-1">Submitted By</span>
              {ticket.user_id ? (
                <Link
                  href={`/users/${ticket.user_id}`}
                  className="font-semibold text-primary-lime hover:underline"
                >
                  View user profile →
                </Link>
              ) : (
                <span className="font-semibold text-white">—</span>
              )}
            </div>
          </div>

          <div>
            <span className="text-slate-400 block mb-1">Message</span>
            <p className="text-slate-300 leading-relaxed max-w-3xl whitespace-pre-line">
              {ticket.description || "—"}
            </p>
          </div>

          {ticket.admin_reply && (
            <div className="rounded-xl border border-[#16693d] bg-[#0c4728]/20 p-4">
              <span className="text-slate-400 block mb-1">
                Your reply
                {ticket.replied_at ? ` · ${formatDateTime(ticket.replied_at)}` : ""}
              </span>
              <p className="text-slate-200 leading-relaxed whitespace-pre-line">
                {ticket.admin_reply}
              </p>
            </div>
          )}
        </div>
      </div>

      <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
        <div className="bg-[#021424] px-6 py-4 border-b border-dark-border/60">
          <h3 className="text-base font-bold text-white">
            {isResolved ? "Update your reply" : "Reply to this ticket"}
          </h3>
        </div>
        <div className="p-6 space-y-4">
          <textarea
            value={reply}
            onChange={(e) => setReply(e.target.value)}
            rows={6}
            placeholder="Write the response the user will receive…"
            className="w-full resize-none rounded-xl bg-[#021424] border border-[#0a3452] px-4 py-3 text-xs text-white placeholder-slate-500 focus:border-primary-lime outline-none"
          />

          {replyError && (
            <p className="text-xs text-red-400 bg-red-500/10 border border-red-500/30 rounded-lg px-3 py-2">
              {replyError}
            </p>
          )}

          <CustomButton
            title={isResolved ? "Update Reply" : "Send Reply & Mark as Solved"}
            function={handleOpenConfirm}
            variant="primary"
            loading={isReplying}
            className="!py-3.5 !px-8 font-bold !rounded-2xl"
          />
        </div>
      </div>

      <WarningToaster
        isOpen={toasterOpen}
        onClose={() => setToasterOpen(false)}
        onConfirm={handleConfirmResolve}
        loading={isReplying}
        title="Mark as Resolved !"
        message="Are you sure you want to send this reply and mark the ticket as resolved? The user will be notified that their issue has been addressed."
      />
    </div>
  );
}

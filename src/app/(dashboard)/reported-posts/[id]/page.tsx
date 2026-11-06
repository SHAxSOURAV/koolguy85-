"use client";

import React, { useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { useParams, useRouter } from "next/navigation";
import { App, Select } from "antd";
import UserAvatar from "@/components/common/UserAvatar";
import CustomButton from "@/components/common/CustomButton";
import ReportStatusBadge from "@/components/reports/ReportStatusBadge";
import { ErrorState, SkeletonBlock } from "@/components/common/QueryStateView";
import { WarningToaster } from "@/components/toaster";
import {
  useBanPostAuthorMutation,
  useDeleteReportedPostMutation,
  useGetReportedPostByIdQuery,
  useHideReportedPostMutation,
  useUpdateReportStatusMutation,
} from "@/redux/features/reports/reportsApi";
import { getApiErrorMessage } from "@/utils/apiError";
import { formatDate } from "@/utils/user";
import { isReportPending, moderationSummary } from "@/utils/report";

type ActionKind = "ban" | "delete" | "hide" | "resolve" | "dismiss";

/** null = permanent ban. */
const BAN_DURATIONS: { value: string; label: string; days: number | null }[] = [
  { value: "7", label: "7 days", days: 7 },
  { value: "30", label: "30 days", days: 30 },
  { value: "90", label: "90 days", days: 90 },
  { value: "permanent", label: "Permanent", days: null },
];

export default function ReportDetailsPage() {
  const router = useRouter();
  const params = useParams<{ id: string }>();
  const reportId = params?.id ?? "";
  const { message } = App.useApp();

  const [pendingAction, setPendingAction] = useState<ActionKind | null>(null);
  const [reason, setReason] = useState("");
  const [banDuration, setBanDuration] = useState("7");

  const { data, isLoading, isError, error, refetch } = useGetReportedPostByIdQuery(reportId, {
    skip: !reportId,
  });

  const [banAuthor, { isLoading: isBanning }] = useBanPostAuthorMutation();
  const [deletePost, { isLoading: isDeleting }] = useDeleteReportedPostMutation();
  const [hidePost, { isLoading: isHiding }] = useHideReportedPostMutation();
  const [updateStatus, { isLoading: isUpdatingStatus }] = useUpdateReportStatusMutation();
  const isMutating = isBanning || isDeleting || isHiding || isUpdatingStatus;

  const report = data?.report;

  const closeAction = () => {
    setPendingAction(null);
    setReason("");
  };

  const handleConfirm = async () => {
    if (!pendingAction || !report) return;
    const trimmedReason = reason.trim();

    try {
      switch (pendingAction) {
        case "ban": {
          const duration = BAN_DURATIONS.find((option) => option.value === banDuration);
          await banAuthor({
            reportId: report.id,
            days: duration?.days ?? null,
            reason: trimmedReason,
          }).unwrap();
          message.success(
            duration?.days
              ? `Author banned for ${duration.days} days.`
              : "Author banned permanently."
          );
          break;
        }
        case "delete":
          await deletePost({ reportId: report.id, reason: trimmedReason }).unwrap();
          message.success("Post deleted from the platform.");
          break;
        case "hide":
          await hidePost({
            reportId: report.id,
            is_hidden: !report.is_post_hidden,
            reason: trimmedReason || undefined,
          }).unwrap();
          message.success(
            report.is_post_hidden ? "Post restored to the public feed." : "Post hidden from the feed."
          );
          break;
        case "resolve":
          await updateStatus({
            reportId: report.id,
            status: "resolved",
            action_taken: trimmedReason,
          }).unwrap();
          message.success("Report marked as resolved.");
          break;
        case "dismiss":
          await updateStatus({
            reportId: report.id,
            status: "dismissed",
            action_taken: trimmedReason,
          }).unwrap();
          message.success("Report dismissed.");
          break;
      }
      closeAction();
    } catch (err) {
      message.error(getApiErrorMessage(err, "The action could not be completed."));
    }
  };

  const backButton = (
    <button
      onClick={() => router.back()}
      className="flex items-center gap-2 text-xl font-bold text-white hover:text-primary-lime"
    >
      <Image src="/back-array.svg" alt="Back" width={30} height={30} /> Report Details
    </button>
  );

  if (isLoading) {
    return (
      <div className="space-y-5">
        {backButton}
        <SkeletonBlock className="h-48 !rounded-2xl" />
        <SkeletonBlock className="h-32 !rounded-2xl" />
        <SkeletonBlock className="h-32 !rounded-2xl" />
      </div>
    );
  }

  if (isError || !report) {
    return (
      <div className="space-y-5">
        {backButton}
        <ErrorState
          message={getApiErrorMessage(error, "Could not load this report.")}
          onRetry={refetch}
        />
      </div>
    );
  }

  const flags = moderationSummary(report);
  const isPending = isReportPending(report.status);

  const toasterCopy: Record<ActionKind, { title: string; body: string; confirm: string }> = {
    ban: {
      title: "Ban Post Author !",
      body: `This blocks ${report.post_owner_name || "the author"} from signing in and resolves the report. Pick a duration and record a reason.`,
      confirm: "Ban Author",
    },
    delete: {
      title: "Delete Post !",
      body: "The post is removed from every public and profile feed. This resolves the report and cannot be undone from here.",
      confirm: "Delete Post",
    },
    hide: report.is_post_hidden
      ? {
          title: "Unhide Post !",
          body: "The post returns to the public community feed.",
          confirm: "Unhide",
        }
      : {
          title: "Hide Post !",
          body: "Only the author will still see this post in their own feed. Nobody else will see it in community or following feeds.",
          confirm: "Hide Post",
        },
    resolve: {
      title: "Resolve Report !",
      body: "Mark this report as reviewed and completed. Record what action was taken.",
      confirm: "Resolve",
    },
    dismiss: {
      title: "Dismiss Report !",
      body: "Mark this report as not actionable. Record why it was dismissed.",
      confirm: "Dismiss",
    },
  };

  return (
    <div className="space-y-5">
      {backButton}

      <Section title="Report Information">
        <div className="grid grid-cols-1 gap-5 text-xs md:grid-cols-2">
          <Info label="Reported On" value={report.reported_on || formatDate(report.created_at)} />
          <div>
            <span className="mb-1 block text-slate-400">Report Status</span>
            <ReportStatusBadge status={report.status} />
          </div>
          <Info label="Report Type" value={report.report_type || "—"} />
          <Info
            label="Other Reports On This Post"
            value={String(data?.all_reports_on_post_count ?? 1)}
          />
          <div className="md:col-span-2">
            <Info label="Brief Description" value={report.description || "No description provided."} />
          </div>
          {flags.length > 0 && (
            <div className="md:col-span-2">
              <span className="mb-1 block text-slate-400">Actions Already Taken</span>
              <span className="font-semibold text-[#ff9f0a]">{flags.join(" · ")}</span>
            </div>
          )}
        </div>
      </Section>

      <Section title="Reported By">
        <div className="flex flex-wrap items-center justify-between gap-4 text-xs">
          <div className="flex items-center gap-3">
            <UserAvatar
              name={report.reporter_name || "Unknown"}
              size="sm"
              src={report.reporter_avatar || undefined}
            />
            <div className="flex flex-col">
              <span className="text-white font-semibold">{report.reporter_name || "Unknown"}</span>
              <span className="text-slate-400">{report.reporter_username || "—"}</span>
            </div>
          </div>
          {report.reporter_id && (
            <Link
              href={`/users/${report.reporter_id}`}
              className="font-bold text-primary-lime hover:underline"
            >
              View reporter profile →
            </Link>
          )}
        </div>
      </Section>

      <Section title="Reported Post">
        <div className="flex flex-wrap items-start justify-between gap-4 text-xs">
          <div className="flex items-start gap-4 min-w-0">
            {report.post_image_url ? (
              /* eslint-disable-next-line @next/next/no-img-element */
              <img
                src={report.post_image_url}
                alt="Reported post"
                className="h-20 w-28 rounded-lg object-cover shrink-0"
              />
            ) : (
              <div className="h-20 w-28 rounded-lg bg-[#021424] border border-dark-borderLight shrink-0" />
            )}
            <div className="min-w-0 space-y-2">
              <p className="text-slate-200 leading-relaxed">{report.post_title || "No caption"}</p>
              <div className="flex items-center gap-3">
                <UserAvatar
                  name={report.post_owner_name || "Unknown"}
                  size="sm"
                  src={report.post_owner_avatar || undefined}
                />
                <div className="flex flex-col">
                  <span
                    className={`font-semibold ${report.is_owner_blocked ? "text-[#ff5252]" : "text-white"}`}
                  >
                    {report.post_owner_name || "Unknown"}
                    {report.is_owner_blocked ? " (blocked)" : ""}
                  </span>
                  <span className="text-slate-400">{report.post_owner_username || "—"}</span>
                </div>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {report.post_owner_id && (
              <Link
                href={`/users/${report.post_owner_id}`}
                className="font-bold text-primary-lime hover:underline"
              >
                Author profile →
              </Link>
            )}
            {report.post_id && (
              <Link
                href={`/posts/${report.post_id}`}
                title="View community post"
                className="table-eye-action flex h-9 w-9 items-center justify-center text-primary-lime"
              >
                <Image src="/eye.svg" alt="View community post" width={17} height={17} />
              </Link>
            )}
          </div>
        </div>
      </Section>

      <div className="flex flex-wrap items-center gap-3">
        {!report.is_post_deleted && (
          <CustomButton
            title={report.is_post_hidden ? "Unhide Post" : "Hide Post"}
            function={() => setPendingAction("hide")}
            variant="secondary"
            className="!px-6 !py-3 !rounded-xl"
          />
        )}

        {!report.is_post_deleted && (
          <CustomButton
            title="Delete Post"
            function={() => setPendingAction("delete")}
            variant="danger"
            className="!px-6 !py-3 !rounded-xl"
          />
        )}

        {!report.is_owner_blocked && (
          <CustomButton
            title="Ban Author"
            function={() => setPendingAction("ban")}
            variant="danger"
            className="!px-6 !py-3 !rounded-xl !bg-[#571818] !border-[#8a2424] !text-white"
          />
        )}

        {isPending && (
          <>
            <CustomButton
              title="Mark as Resolved"
              function={() => setPendingAction("resolve")}
              variant="primary"
              icon={<StatusIcon />}
              className="!px-6 !py-3 !rounded-xl"
            />
            <CustomButton
              title="Dismiss Report"
              function={() => setPendingAction("dismiss")}
              variant="ghost"
              className="!px-6 !py-3 !rounded-xl"
            />
          </>
        )}
      </div>

      <WarningToaster
        isOpen={pendingAction !== null}
        onClose={closeAction}
        onConfirm={handleConfirm}
        loading={isMutating}
        title={pendingAction ? toasterCopy[pendingAction].title : ""}
        message={pendingAction ? toasterCopy[pendingAction].body : ""}
        confirmText={pendingAction ? toasterCopy[pendingAction].confirm : "Confirm"}
        withReason
        reasonValue={reason}
        onReasonChange={setReason}
        reasonLabel={
          pendingAction === "resolve" || pendingAction === "dismiss" ? "Action taken" : "Reason"
        }
        reasonPlaceholder={
          pendingAction === "resolve" || pendingAction === "dismiss"
            ? "Record what the moderation team decided"
            : "Record why this action is being taken"
        }
        // Everything except hide writes to an audit trail, so demand a note.
        reasonRequired={pendingAction !== "hide"}
      >
        {pendingAction === "ban" && (
          <div className="mb-5 text-left">
            <label className="mb-2 block text-xs font-semibold text-slate-300">Ban duration</label>
            <Select
              value={banDuration}
              onChange={setBanDuration}
              className="w-full !h-10"
              options={BAN_DURATIONS.map(({ value, label }) => ({ value, label }))}
            />
          </div>
        )}
      </WarningToaster>
    </div>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="overflow-x-auto rounded-2xl border border-dark-borderLight bg-dark-card">
      <h2 className="border-b border-dark-border px-5 py-4 text-sm font-bold italic text-white">
        {title}
      </h2>
      <div className="p-5">{children}</div>
    </section>
  );
}

function Info({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <span className="mb-1 block text-slate-400">{label}</span>
      <span className="font-semibold text-white">{value}</span>
    </div>
  );
}

function StatusIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="m5 12 4 4L19 6" />
    </svg>
  );
}

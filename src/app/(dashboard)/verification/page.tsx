"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { App, Table } from "antd";
import type { ColumnsType } from "antd/es/table";
import UserAvatar from "@/components/common/UserAvatar";
import StatusBadge from "@/components/common/StatusBadge";
import { EmptyState, ErrorState } from "@/components/common/QueryStateView";
import VerificationFilterHeader, {
  type VerificationStatusFilter,
} from "@/components/verification/VerificationFilterHeader";
import VerificationActionButtons from "@/components/verification/VerificationActionButtons";
import { WarningToaster } from "@/components/toaster";
import {
  useApproveVerificationMutation,
  useGetHiddenVerificationsQuery,
  useGetVerificationsQuery,
  useHideVerificationMutation,
  useRejectVerificationMutation,
} from "@/redux/features/verifications/verificationsApi";
import { getApiErrorMessage } from "@/utils/apiError";
import { formatDate } from "@/utils/user";
import {
  applicantName,
  isAwaitingReview,
  verificationStatusLabel,
  verificationStatusTone,
} from "@/utils/verification";
import type { VerificationRequest } from "@/types/verification";

const PAGE_SIZE = 10;

type PendingAction =
  | { kind: "approve" | "reject" | "hide"; request: VerificationRequest }
  | null;

export default function VerificationPage() {
  const { message } = App.useApp();

  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState<VerificationStatusFilter>("all");
  const [showHidden, setShowHidden] = useState(false);
  const [page, setPage] = useState(1);

  const [pendingAction, setPendingAction] = useState<PendingAction>(null);
  const [reason, setReason] = useState("");

  useEffect(() => {
    setPage(1);
  }, [statusFilter, showHidden]);

  const query = useMemo(
    () => ({
      page,
      size: PAGE_SIZE,
      status: statusFilter === "all" ? undefined : statusFilter,
    }),
    [page, statusFilter]
  );

  const activeQueue = useGetVerificationsQuery({ ...query, is_hidden: false }, { skip: showHidden });
  const hiddenQueue = useGetHiddenVerificationsQuery(query, { skip: !showHidden });
  const active = showHidden ? hiddenQueue : activeQueue;

  const [approve, { isLoading: isApproving }] = useApproveVerificationMutation();
  const [reject, { isLoading: isRejecting }] = useRejectVerificationMutation();
  const [hide, { isLoading: isHiding }] = useHideVerificationMutation();
  const isMutating = isApproving || isRejecting || isHiding;

  // The list endpoints expose no `search` param, so this narrows the loaded page only.
  const visibleItems = useMemo(() => {
    const items = active.data?.items ?? [];
    const term = searchTerm.trim().toLowerCase();
    if (!term) return items;
    return items.filter((item) => {
      const name = applicantName(item.user_details).toLowerCase();
      const email = item.user_details?.email?.toLowerCase() ?? "";
      return name.includes(term) || email.includes(term);
    });
  }, [active.data, searchTerm]);

  const openAction = (kind: "approve" | "reject" | "hide", request: VerificationRequest) => {
    setReason("");
    setPendingAction({ kind, request });
  };

  const closeAction = () => {
    setPendingAction(null);
    setReason("");
  };

  const handleConfirm = async () => {
    if (!pendingAction) return;
    const { kind, request } = pendingAction;
    const name = applicantName(request.user_details);

    try {
      if (kind === "approve") {
        await approve(request.id).unwrap();
        message.success(`Verification approved for ${name}.`);
      } else if (kind === "reject") {
        await reject({ verificationId: request.id, rejection_reason: reason.trim() }).unwrap();
        message.success(`Verification rejected for ${name}.`);
      } else {
        const nextHidden = !request.is_hidden;
        await hide({
          verificationId: request.id,
          is_hidden: nextHidden,
          reason: reason.trim() || undefined,
        }).unwrap();
        message.success(
          nextHidden ? "Request hidden from the review queue." : "Request restored to the review queue."
        );
      }
      closeAction();
    } catch (error) {
      message.error(getApiErrorMessage(error, "The action could not be completed."));
    }
  };

  const columns: ColumnsType<VerificationRequest> = useMemo(
    () => [
      {
        title: "User Name",
        key: "name",
        align: "start",
        render: (_value, record) => {
          const name = applicantName(record.user_details);
          return (
            <Link href={`/verification/${record.id}`} className="flex items-center gap-3 group">
              <UserAvatar
                name={name}
                size="sm"
                src={record.user_details?.profile_picture || undefined}
              />
              <span className="font-semibold text-white group-hover:text-primary-lime transition-colors">
                {name}
              </span>
            </Link>
          );
        },
      },
      {
        title: "Email",
        key: "email",
        align: "start",
        render: (_value, record) => (
          <span className="text-slate-300 text-xs">{record.user_details?.email || "—"}</span>
        ),
      },
      {
        title: "Submitted On",
        key: "submittedOn",
        align: "start",
        render: (_value, record) => (
          <span className="text-slate-300 text-xs">{formatDate(record.created_at)}</span>
        ),
      },
      {
        title: "Status",
        key: "status",
        align: "start",
        render: (_value, record) => (
          <StatusBadge
            status={verificationStatusTone(record.status)}
            label={verificationStatusLabel(record.status)}
          />
        ),
      },
      {
        title: "Actions",
        key: "actions",
        align: "start",
        width: 180,
        render: (_value, record) => (
          <VerificationActionButtons
            verificationId={record.id}
            canReview={isAwaitingReview(record.status)}
            isHidden={Boolean(record.is_hidden)}
            disabled={isMutating && pendingAction?.request.id === record.id}
            onApprove={() => openAction("approve", record)}
            onReject={() => openAction("reject", record)}
            onToggleHidden={() => openAction("hide", record)}
          />
        ),
      },
    ],
    [isMutating, pendingAction]
  );

  const toasterCopy = (() => {
    if (!pendingAction) return { title: "", body: "" };
    const { kind, request } = pendingAction;
    const name = applicantName(request.user_details);

    if (kind === "approve") {
      return {
        title: "Approve Verification !",
        body: `Are you sure you want to approve verification for ${name}? They will be marked as identity verified and notified in-app.`,
      };
    }
    if (kind === "reject") {
      return {
        title: "Reject Verification !",
        body: `Are you sure you want to reject verification for ${name}? The reason below is sent to them in an in-app notification.`,
      };
    }
    return request.is_hidden
      ? {
          title: "Restore Request !",
          body: "This request will move back into the active review queue.",
        }
      : {
          title: "Hide Request !",
          body: "This request will be hidden from the active review queue. You can restore it from the Hidden tab.",
        };
  })();

  const isRejectAction = pendingAction?.kind === "reject";

  return (
    <div className="space-y-6">
      <VerificationFilterHeader
        searchTerm={searchTerm}
        onSearchChange={setSearchTerm}
        statusFilter={statusFilter}
        onStatusFilterChange={setStatusFilter}
        showHidden={showHidden}
        onShowHiddenChange={setShowHidden}
      />

      {active.isError ? (
        <ErrorState
          message={getApiErrorMessage(active.error, "Could not load verification requests.")}
          onRetry={active.refetch}
        />
      ) : (
        <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-5 shadow-none">
          <div className="overflow-x-auto">
            <Table
              columns={columns}
              dataSource={visibleItems}
              rowKey="id"
              loading={active.isFetching}
              pagination={{
                current: page,
                pageSize: PAGE_SIZE,
                total: active.data?.total ?? 0,
                onChange: setPage,
                position: ["bottomCenter"],
                showSizeChanger: false,
                showTotal: (total, range) => (
                  <span className="text-xs text-slate-400">
                    {range[0]}-{range[1]} of {total} requests
                  </span>
                ),
              }}
              locale={{
                emptyText: (
                  <EmptyState
                    message={
                      searchTerm
                        ? `No request on this page matches "${searchTerm}".`
                        : showHidden
                          ? "No hidden verification requests."
                          : "No verification requests in the review queue."
                    }
                    className="!border-0 !bg-transparent"
                  />
                ),
              }}
              className="table-border-dividers w-full min-w-[650px]"
            />
          </div>
        </div>
      )}

      <WarningToaster
        isOpen={pendingAction !== null}
        onClose={closeAction}
        onConfirm={handleConfirm}
        loading={isMutating}
        title={toasterCopy.title}
        message={toasterCopy.body}
        withReason={pendingAction?.kind !== "approve"}
        reasonValue={reason}
        onReasonChange={setReason}
        reasonLabel={isRejectAction ? "Rejection reason" : "Reason"}
        reasonPlaceholder={
          isRejectAction
            ? "Explain what the applicant needs to fix"
            : "Add a short reason (optional)"
        }
        reasonRequired={isRejectAction}
      />
    </div>
  );
}

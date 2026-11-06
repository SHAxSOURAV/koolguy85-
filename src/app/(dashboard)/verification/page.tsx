"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { App, Table } from "antd";
import type { ColumnsType } from "antd/es/table";
import UserAvatar from "@/components/common/UserAvatar";
import StatusBadge from "@/components/common/StatusBadge";
import { EmptyState, ErrorState } from "@/components/common/QueryStateView";
import CustomPagination from "@/components/common/CustomPagination";
import VerificationFilterHeader, {
  type VerificationStatusFilter,
} from "@/components/verification/VerificationFilterHeader";
import VerificationActionButtons from "@/components/verification/VerificationActionButtons";
import { WarningToaster } from "@/components/toaster";
import {
  useApproveVerificationMutation,
  useDeleteVerificationDocumentsMutation,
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

type PendingAction =
  | { kind: "approve" | "reject" | "hide" | "delete_nid"; request: VerificationRequest }
  | null;

const VALID_STATUS_FILTERS: VerificationStatusFilter[] = [
  "all",
  "pending_admin_approval",
  "draft",
  "approved",
  "rejected",
  "hidden",
];

export default function VerificationPage() {
  const { message } = App.useApp();
  const searchParams = useSearchParams();
  const initialStatus = searchParams.get("status") as VerificationStatusFilter | null;

  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState<VerificationStatusFilter>(
    initialStatus && VALID_STATUS_FILTERS.includes(initialStatus)
      ? initialStatus
      : "pending_admin_approval"
  );
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);

  const [pendingAction, setPendingAction] = useState<PendingAction>(null);
  const [reason, setReason] = useState("");

  useEffect(() => {
    const sp = searchParams.get("status") as VerificationStatusFilter | null;
    if (sp && VALID_STATUS_FILTERS.includes(sp)) {
      setStatusFilter(sp);
    }
  }, [searchParams]);

  useEffect(() => {
    setPage(1);
  }, [statusFilter, pageSize]);

  const isHiddenFilter = statusFilter === "hidden";

  const query = useMemo(
    () => ({
      page,
      size: pageSize,
      status:
        statusFilter === "all" || statusFilter === "hidden"
          ? undefined
          : statusFilter,
    }),
    [page, pageSize, statusFilter]
  );

  const activeQueue = useGetVerificationsQuery(
    { ...query, is_hidden: false },
    { skip: isHiddenFilter }
  );
  const hiddenQueue = useGetHiddenVerificationsQuery(query, {
    skip: !isHiddenFilter,
  });
  const active = isHiddenFilter ? hiddenQueue : activeQueue;

  const [approve, { isLoading: isApproving }] = useApproveVerificationMutation();
  const [reject, { isLoading: isRejecting }] = useRejectVerificationMutation();
  const [hide, { isLoading: isHiding }] = useHideVerificationMutation();
  const [deleteNidDocs, { isLoading: isDeletingNid }] = useDeleteVerificationDocumentsMutation();
  const isMutating = isApproving || isRejecting || isHiding || isDeletingNid;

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

  const openAction = (kind: "approve" | "reject" | "hide" | "delete_nid", request: VerificationRequest) => {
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
      } else if (kind === "delete_nid") {
        await deleteNidDocs(request.id).unwrap();
        message.success(`NID document files and selfie purged successfully for ${name}. Verification status remains unaffected.`);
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
        width: 210,
        render: (_value, record) => (
          <VerificationActionButtons
            verificationId={record.id}
            canReview={isAwaitingReview(record.status)}
            isHidden={Boolean(record.is_hidden)}
            isNidPurged={Boolean(record.files_purged)}
            disabled={isMutating && pendingAction?.request.id === record.id}
            onApprove={() => openAction("approve", record)}
            onReject={() => openAction("reject", record)}
            onToggleHidden={() => openAction("hide", record)}
            onDeleteNid={() => openAction("delete_nid", record)}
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
    if (kind === "delete_nid") {
      return {
        title: "Delete NID Document Files !",
        body: `Are you sure you want to permanently delete the uploaded NID document files and selfie for ${name}? The files will be deleted from storage and database. Verification status (${verificationStatusLabel(request.status)}) will NOT be changed.`,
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
              pagination={false}
              locale={{
                emptyText: (
                  <EmptyState
                    message={
                      searchTerm
                        ? `No request on this page matches "${searchTerm}".`
                        : statusFilter === "hidden"
                          ? "No hidden verification requests."
                          : statusFilter === "pending_admin_approval"
                            ? "No pending verification requests."
                            : statusFilter === "draft"
                              ? "No verification requests without selfie."
                              : statusFilter === "approved"
                                ? "No approved verification requests."
                                : statusFilter === "rejected"
                                  ? "No rejected verification requests."
                                  : "No verification requests found."
                    }
                    className="!border-0 !bg-transparent"
                  />
                ),
              }}
              className="table-border-dividers w-full min-w-[650px]"
            />
          </div>

          <CustomPagination
            current={page}
            total={active.data?.total ?? 0}
            pageSize={pageSize}
            pageSizeOptions={[10, 20, 50, 100]}
            onPageChange={setPage}
            onPageSizeChange={setPageSize}
            itemLabel="requests"
            className="mt-4 rounded-xl"
          />
        </div>
      )}

      <WarningToaster
        isOpen={pendingAction !== null}
        onClose={closeAction}
        onConfirm={handleConfirm}
        loading={isMutating}
        title={toasterCopy.title}
        message={toasterCopy.body}
        withReason={pendingAction?.kind !== "approve" && pendingAction?.kind !== "delete_nid"}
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

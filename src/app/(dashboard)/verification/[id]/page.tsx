"use client";

import React, { useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { App } from "antd";
import CustomButton from "@/components/common/CustomButton";
import UserAvatar from "@/components/common/UserAvatar";
import { ErrorState, SkeletonBlock } from "@/components/common/QueryStateView";
import VerificationUserCard from "@/components/verification/VerificationUserCard";
import VerificationInfoCard from "@/components/verification/VerificationInfoCard";
import IdPhotoModal from "@/components/verification/IdPhotoModal";
import { WarningToaster } from "@/components/toaster";
import {
  useApproveVerificationMutation,
  useBanVerificationApplicantMutation,
  useDeleteVerificationDocumentsMutation,
  useGetVerificationByIdQuery,
  useHideVerificationMutation,
  useRejectVerificationMutation,
} from "@/redux/features/verifications/verificationsApi";
import { getApiErrorMessage } from "@/utils/apiError";
import { applicantName, isAwaitingReview, verificationNote } from "@/utils/verification";

type ActionKind = "approve" | "reject" | "hide" | "ban" | "delete_nid";

export default function VerificationDetailPage() {
  const router = useRouter();
  const params = useParams<{ id: string }>();
  const verificationId = params?.id ?? "";
  const { message } = App.useApp();

  const [pendingAction, setPendingAction] = useState<ActionKind | null>(null);
  const [reason, setReason] = useState("");
  const [previewSrc, setPreviewSrc] = useState<string | null>(null);

  const {
    data: request,
    isLoading,
    isError,
    error,
    refetch,
  } = useGetVerificationByIdQuery(verificationId, { skip: !verificationId });

  const [approve, { isLoading: isApproving }] = useApproveVerificationMutation();
  const [reject, { isLoading: isRejecting }] = useRejectVerificationMutation();
  const [hide, { isLoading: isHiding }] = useHideVerificationMutation();
  const [ban, { isLoading: isBanning }] = useBanVerificationApplicantMutation();
  const [deleteNidDocs, { isLoading: isDeletingNid }] = useDeleteVerificationDocumentsMutation();
  const isMutating = isApproving || isRejecting || isHiding || isBanning || isDeletingNid;

  const closeAction = () => {
    setPendingAction(null);
    setReason("");
  };

  const handleConfirm = async () => {
    if (!pendingAction || !request) return;
    const name = applicantName(request.user_details);

    try {
      switch (pendingAction) {
        case "approve":
          await approve(request.id).unwrap();
          message.success(`Verification approved for ${name}.`);
          break;
        case "reject":
          await reject({ verificationId: request.id, rejection_reason: reason.trim() }).unwrap();
          message.success(`Verification rejected for ${name}.`);
          break;
        case "hide": {
          const nextHidden = !request.is_hidden;
          await hide({
            verificationId: request.id,
            is_hidden: nextHidden,
            reason: reason.trim() || undefined,
          }).unwrap();
          message.success(
            nextHidden ? "Request hidden from the review queue." : "Request restored to the review queue."
          );
          break;
        }
        case "ban":
          await ban({ verificationId: request.id, reason: reason.trim() }).unwrap();
          message.success(`${name} has been banned and signed out.`);
          break;
        case "delete_nid":
          await deleteNidDocs(request.id).unwrap();
          message.success("NID document files and selfie purged successfully. Verification status remains unaffected.");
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
      className="flex items-center gap-2 text-xl font-bold text-white hover:text-primary-lime transition-colors  mb-2"
    >
      <span className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity">
        <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
      </span>
      <span>Verification</span>
    </button>
  );

  if (isLoading) {
    return (
      <div className="space-y-6">
        {backButton}
        <SkeletonBlock className="h-24 w-24 !rounded-[28px]" />
        <SkeletonBlock className="h-60 !rounded-2xl" />
        <SkeletonBlock className="h-64 !rounded-2xl" />
      </div>
    );
  }

  if (isError || !request) {
    return (
      <div className="space-y-6">
        {backButton}
        <ErrorState
          message={getApiErrorMessage(error, "Could not load this verification request.")}
          onRetry={refetch}
        />
      </div>
    );
  }

  const name = applicantName(request.user_details);
  const avatarUrl = request.user_details?.profile_picture;
  const note = verificationNote(request);
  const canReview = isAwaitingReview(request.status);
  const isBlocked = Boolean(request.user_details?.is_blocked);

  const toasterCopy: Record<ActionKind, { title: string; body: string }> = {
    approve: {
      title: "Approve Verification !",
      body: `Are you sure you want to approve verification for ${name}? They will be marked as identity verified and notified in-app.`,
    },
    reject: {
      title: "Reject Verification !",
      body: `Are you sure you want to reject verification for ${name}? The reason below is sent to them in an in-app notification.`,
    },
    hide: request.is_hidden
      ? {
          title: "Restore Request !",
          body: "This request will move back into the active review queue.",
        }
      : {
          title: "Hide Request !",
          body: "This request will be hidden from the active review queue. You can restore it from the Hidden tab.",
        },
    ban: {
      title: "Ban Applicant !",
      body: `This immediately blocks ${name}, rejects this request and revokes their active sessions. This cannot be undone from here.`,
    },
    delete_nid: {
      title: "Delete NID Document Files !",
      body: `Are you sure you want to permanently delete the uploaded NID document files and selfie for ${name}? The files will be deleted from storage and database. User verification status will NOT be changed.`,
    },
  };

  const needsReason = pendingAction === "reject" || pendingAction === "ban";

  return (
    <div className="space-y-6">
      {backButton}

      <div className="space-y-6 w-full ">
        <button
          type="button"
          onClick={() => avatarUrl && setPreviewSrc(avatarUrl)}
          disabled={!avatarUrl}
          aria-label={`View ${name} profile photo`}
          className="group w-20 h-20 sm:w-24 sm:h-24 rounded-[28px] bg-[#09263e] border border-[#11426b] hover:border-primary-lime flex items-center justify-center shadow-xl overflow-hidden relative cursor-pointer transition-colors disabled:cursor-default"
        >
          <UserAvatar
            name={name}
            size="xl"
            src={avatarUrl || undefined}
            className="w-full h-full rounded-none text-xl"
          />
          <span className="absolute inset-0 z-10 bg-black/0 group-hover:bg-black/20 transition-colors" />
        </button>

        <VerificationUserCard request={request} />

        {note && (
          <p className="rounded-xl border border-[#7a2228] bg-[#3d161a]/40 px-4 py-3 text-xs text-slate-300">
            {note}
          </p>
        )}

        <VerificationInfoCard request={request} />

        {request.user_details?.user_id && (
          <Link
            href={`/users/${request.user_details.user_id}`}
            className="inline-block text-xs font-bold text-primary-lime hover:underline"
          >
            View full user profile →
          </Link>
        )}

        <div className="flex flex-wrap items-center gap-4 pt-4">
          {canReview && (
            <CustomButton
              title="Approve Verification"
              function={() => setPendingAction("approve")}
              variant="primary"
              icon={<span className="font-extrabold text-dark-main">✓</span>}
              className="!py-3.5 !px-8 font-bold !rounded-2xl"
            />
          )}

          {request.status !== "rejected" && (
            <CustomButton
              title="Reject Verification"
              function={() => setPendingAction("reject")}
              variant="danger"
              icon={<span className="font-extrabold">🚫</span>}
              className="!py-3.5 !px-8 font-bold !rounded-2xl"
            />
          )}

          <CustomButton
            title={request.is_hidden ? "Restore to Queue" : "Hide from Queue"}
            function={() => setPendingAction("hide")}
            variant="secondary"
            className="!py-3.5 !px-8 font-bold !rounded-2xl"
          />

          {!isBlocked && (
            <CustomButton
              title="Ban Applicant"
              function={() => setPendingAction("ban")}
              variant="danger"
              className="!py-3.5 !px-8 font-bold !rounded-2xl !bg-[#571818] !border-[#8a2424] !text-white"
            />
          )}

          {Boolean(request.files_purged) ? (
            <div className="flex items-center gap-2 rounded-2xl border border-slate-700 bg-slate-800/60 px-5 py-3 text-xs text-slate-400">
              <span>🗑️</span>
              <span>NID files purged from storage</span>
            </div>
          ) : (
            <CustomButton
              title="Delete NID Data"
              function={() => setPendingAction("delete_nid")}
              variant="danger"
              icon={<Image src="/delete.svg" alt="Delete NID" width={16} height={16} className="w-4 h-4" />}
              className="!py-3.5 !px-8 font-bold !rounded-2xl !bg-[#571818] !border-[#8a2424] !text-white hover:!bg-[#6e1e1e]"
            />
          )}
        </div>
      </div>

      <WarningToaster
        isOpen={pendingAction !== null}
        onClose={closeAction}
        onConfirm={handleConfirm}
        loading={isMutating}
        title={pendingAction ? toasterCopy[pendingAction].title : ""}
        message={pendingAction ? toasterCopy[pendingAction].body : ""}
        withReason={pendingAction !== "approve" && pendingAction !== "delete_nid"}
        reasonValue={reason}
        onReasonChange={setReason}
        reasonLabel={
          pendingAction === "reject" ? "Rejection reason" : pendingAction === "ban" ? "Ban reason" : "Reason"
        }
        reasonPlaceholder={
          pendingAction === "reject"
            ? "Explain what the applicant needs to fix"
            : pendingAction === "ban"
              ? "Record why this account is being banned"
              : "Add a short reason (optional)"
        }
        reasonRequired={needsReason}
      />

      <IdPhotoModal
        isOpen={previewSrc !== null}
        onClose={() => setPreviewSrc(null)}
        imageSrc={previewSrc ?? undefined}
      />
    </div>
  );
}

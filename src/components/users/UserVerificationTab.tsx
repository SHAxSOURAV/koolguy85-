"use client";

import React, { useState } from "react";
import Link from "next/link";
import { App } from "antd";
import CustomButton from "@/components/common/CustomButton";
import StatusBadge from "@/components/common/StatusBadge";
import { ErrorState, SkeletonBlock } from "@/components/common/QueryStateView";
import IdPhotoModal from "@/components/verification/IdPhotoModal";
import { WarningToaster } from "@/components/toaster";
import {
  useApproveVerificationMutation,
  useBanVerificationApplicantMutation,
  useDeleteVerificationDocumentsMutation,
  useGetVerificationByIdQuery,
  useGetUserVerificationQuery,
  useHideVerificationMutation,
  useRejectVerificationMutation,
} from "@/redux/features/verifications/verificationsApi";
import type { VerificationRequest } from "@/types/verification";
import { getApiErrorMessage } from "@/utils/apiError";
import { formatDate } from "@/utils/user";
import {
  applicantName,
  formatIdType,
  isAwaitingReview,
  verificationNote,
  verificationStatusLabel,
  verificationStatusTone,
} from "@/utils/verification";

interface UserVerificationTabProps {
  userId: string;
  userName?: string;
  userEmail?: string;
  userAvatar?: string;
  isIdentityVerified?: boolean;
  verificationInfo?: Record<string, unknown> | null;
  userDetails?: Record<string, unknown> | null;
}

type ActionKind = "approve" | "reject" | "hide" | "ban" | "delete_nid";


export default function UserVerificationTab({
  userId,
  userName = "User",
  userEmail,
  userAvatar,
  isIdentityVerified,
  verificationInfo,
  userDetails,
}: UserVerificationTabProps) {
  const { message } = App.useApp();

  const [activeImageSrc, setActiveImageSrc] = useState<string | null>(null);
  const [pendingAction, setPendingAction] = useState<ActionKind | null>(null);
  const [reason, setReason] = useState("");

  // 1. Direct verification ID from user profile envelope (if present)
  const verificationIdFromProp =
    typeof verificationInfo?.id === "string" ? verificationInfo.id : "";

  // 2. Fetch from user verification endpoint (new local backend route)
  const {
    data: userVerifData,
    isLoading: isUserVerifLoading,
    isError: isUserVerifError,
    error: userVerifError,
    refetch: refetchUserVerif,
  } = useGetUserVerificationQuery(userId, { skip: !userId });

  // 3. Fallback or direct fetch using verification ID route (supported on remote server api.reelcirclefishing.com)
  const activeVerificationId =
    userVerifData?.verification?.id || verificationIdFromProp;

  const {
    data: verifByIdData,
    isLoading: isVerifByIdLoading,
    isError: isVerifByIdError,
    error: verifByIdError,
    refetch: refetchVerifById,
  } = useGetVerificationByIdQuery(activeVerificationId, {
    skip: !activeVerificationId,
  });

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

  // Immediate fallback object synthesized from user.verification_info prop if API call is 404
  const fallbackFromProp: VerificationRequest | null =
    verificationInfo && (verificationInfo.id || verificationInfo.status)
      ? {
          id: String(verificationInfo.id || ""),
          user_id: userId,
          status: String(verificationInfo.status || "pending_admin_approval"),
          id_type: (verificationInfo.id_type as string) || null,
          id_front_url: (verificationInfo.id_front_url as string) || null,
          id_back_url: (verificationInfo.id_back_url as string) || null,
          selfie_url: (verificationInfo.selfie_url as string) || null,
          is_agree_accurate: true,
          is_hidden: Boolean(verificationInfo.is_hidden),
          rejection_reason: (verificationInfo.rejection_reason as string) || null,
          hidden_reason: (verificationInfo.hidden_reason as string) || null,
          created_at: (verificationInfo.submitted_at as string) || null,
          updated_at: (verificationInfo.submitted_at as string) || null,
          user_details: {
            user_id: userId,
            full_name: (userDetails?.full_name as string) || userName,
            username: (userDetails?.username as string) || null,
            email: userEmail || null,
            profile_picture: userAvatar || null,
          },
        }
      : null;

  // Resolve best available verification request record
  const request: VerificationRequest | null =
    verifByIdData ?? userVerifData?.verification ?? fallbackFromProp;

  const hasVerification = Boolean(
    request && (request.id || request.id_front_url || request.status)
  );

  const handleConfirm = async () => {
    if (!pendingAction || !request?.id) return;

    const name = applicantName(request.user_details) || userName;

    try {
      switch (pendingAction) {
        case "approve":
          await approve(request.id).unwrap();
          message.success(`Identity verification approved for ${name}.`);
          break;
        case "reject":
          await reject({
            verificationId: request.id,
            rejection_reason: reason.trim(),
          }).unwrap();
          message.success(`Identity verification rejected for ${name}.`);
          break;
        case "hide": {
          const nextHidden = !request.is_hidden;
          await hide({
            verificationId: request.id,
            is_hidden: nextHidden,
            reason: reason.trim() || undefined,
          }).unwrap();
          message.success(
            nextHidden
              ? "Verification request hidden from review queue."
              : "Verification request restored to review queue."
          );
          break;
        }
        case "ban":
          await ban({
            verificationId: request.id,
            reason: reason.trim(),
          }).unwrap();
          message.success(`${name} has been banned and signed out.`);
          break;
        case "delete_nid":
          await deleteNidDocs(request.id).unwrap();
          message.success("NID document files and selfie purged successfully. Verification status remains unaffected.");
          break;
      }
      closeAction();
      refetchUserVerif();
      if (activeVerificationId) refetchVerifById();
    } catch (err) {
      message.error(getApiErrorMessage(err, "The action could not be completed."));
    }
  };

  // Only show loading if we don't already have data to display
  const isLoading =
    (!request && isUserVerifLoading) ||
    (!request && Boolean(activeVerificationId) && isVerifByIdLoading);

  if (isLoading) {
    return (
      <div className="space-y-4">
        <SkeletonBlock className="h-44 !rounded-2xl" />
        <SkeletonBlock className="h-64 !rounded-2xl" />
      </div>
    );
  }

  // 404 indicates missing endpoint on remote build or unverified user — NEVER show a red error card for 404!
  const is404 =
    (userVerifError && typeof userVerifError === "object" && "status" in userVerifError && userVerifError.status === 404) ||
    (verifByIdError && typeof verifByIdError === "object" && "status" in verifByIdError && verifByIdError.status === 404);

  const isFatalError =
    !request &&
    !is404 &&
    (isUserVerifError || (Boolean(activeVerificationId) && isVerifByIdError));

  if (isFatalError) {
    return (
      <div className="py-6">
        <ErrorState
          message={getApiErrorMessage(userVerifError || verifByIdError, "Could not load verification data for this user.")}
          onRetry={() => {
            refetchUserVerif();
            if (activeVerificationId) refetchVerifById();
          }}
        />
      </div>
    );
  }

  // Empty state when user has not submitted verification yet or no record exists
  if (!hasVerification || !request) {
    return (
      <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
        <div className="bg-[#021424] px-5 py-3 border-b border-dark-border/60 flex items-center justify-between">
          <h3 className="text-sm font-bold text-white">Verification Information</h3>
          <StatusBadge status="Pending" label="Unverified" />
        </div>
        <div className="p-8 text-center space-y-4">
          <div className="w-16 h-16 mx-auto rounded-2xl bg-[#09263e] border border-[#11426b] flex items-center justify-center text-2xl text-slate-400">
            🪪
          </div>
          <div className="space-y-1">
            <h4 className="text-base font-semibold text-white">
              No Verification Data Available
            </h4>
            <p className="text-xs text-slate-400 max-w-md mx-auto leading-relaxed">
              This user has not submitted any identity verification documents yet. Once they
              submit their government-issued ID and selfie through the mobile app, their
              submission details and documents will appear here.
            </p>
          </div>
          <div className="inline-flex items-center gap-2 rounded-xl border border-dark-border/40 bg-[#041c2e] px-4 py-2 text-xs text-slate-300">
            <span className="text-slate-500">Account status:</span>
            <span className="font-semibold text-amber-400">
              {(isIdentityVerified ?? userVerifData?.is_identity_verified) ? "Verified" : "Unverified"}
            </span>
            {userEmail && (
              <>
                <span className="text-slate-600">•</span>
                <span className="text-slate-400">{userEmail}</span>
              </>
            )}
          </div>
        </div>
      </div>
    );
  }

  const note = verificationNote(request);
  const canReview = isAwaitingReview(request.status);
  const isBlocked = Boolean(request.user_details?.is_blocked);
  const name = applicantName(request.user_details) || userName;

  const toasterCopy: Record<ActionKind, { title: string; body: string }> = {
    approve: {
      title: "Approve Verification !",
      body: `Are you sure you want to approve identity verification for ${name}? The account will be marked as verified and notified in-app.`,
    },
    reject: {
      title: "Reject Verification !",
      body: `Are you sure you want to reject identity verification for ${name}? The reason below will be sent to them in an in-app notification.`,
    },
    hide: request.is_hidden
      ? {
          title: "Restore Request !",
          body: "This request will be moved back into the active review queue.",
        }
      : {
          title: "Hide Request !",
          body: "This request will be hidden from the active review queue. You can restore it anytime.",
        },
    ban: {
      title: "Ban Applicant !",
      body: `This immediately blocks ${name}, marks verification as rejected, and revokes all active login sessions.`,
    },
    delete_nid: {
      title: "Delete NID Document Files !",
      body: `Are you sure you want to permanently delete the uploaded NID document files and selfie for ${name}? The files will be deleted from storage and database. Verification approval status will NOT be changed.`,
    },
  };

  const needsReason = pendingAction === "reject" || pendingAction === "ban";

  return (
    <div className="space-y-6">
      {/* Rejection / Warning Note */}
      {note && (
        <p className="rounded-xl border border-[#7a2228] bg-[#3d161a]/40 px-4 py-3 text-xs text-slate-300 leading-relaxed">
          {note}
        </p>
      )}

      {/* Main Verification Information Card */}
      <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
        <div className="bg-[#021424] px-5 py-3 border-b border-dark-border/60 flex items-center justify-between">
          <h3 className="text-sm font-bold text-white">Verification Information</h3>
          <div className="flex items-center gap-3">
            <Link
              href={`/verification/${request.id}`}
              className="text-xs font-semibold text-primary-lime hover:underline transition-colors"
            >
              Open in Review Queue →
            </Link>
          </div>
        </div>

        <div className="p-5 space-y-6 text-xs">
          {/* Metadata Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <div>
              <span className="text-slate-400 block mb-1">Identification Type</span>
              <span className="font-semibold text-white text-sm">
                {formatIdType(request.id_type)}
              </span>
            </div>
            <div>
              <span className="text-slate-400 block mb-1">Verification Status</span>
              <StatusBadge
                status={verificationStatusTone(request.status)}
                label={verificationStatusLabel(request.status)}
              />
            </div>
            <div>
              <span className="text-slate-400 block mb-1">Accuracy Declared</span>
              <span
                className={`font-semibold ${
                  request.is_agree_accurate ? "text-primary-lime" : "text-[#ff5252]"
                }`}
              >
                {request.is_agree_accurate ? "Yes" : "No"}
              </span>
            </div>
            <div>
              <span className="text-slate-400 block mb-1">Queue State</span>
              <span className="font-semibold text-white">
                {request.is_hidden ? "Hidden" : "Active Review Queue"}
              </span>
            </div>
          </div>

          {/* Timestamps */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-1 border-t border-dark-border/40">
            <div>
              <span className="text-slate-400 block mb-1">Submitted On</span>
              <span className="font-medium text-slate-200">
                {formatDate(request.created_at)}
              </span>
            </div>
            <div>
              <span className="text-slate-400 block mb-1">Last Updated</span>
              <span className="font-medium text-slate-200">
                {formatDate(request.updated_at)}
              </span>
            </div>
            {request.rejection_reason && (
              <div className="col-span-2">
                <span className="text-slate-400 block mb-1">Rejection Reason</span>
                <span className="font-medium text-[#ff7575]">{request.rejection_reason}</span>
              </div>
            )}
            {request.hidden_reason && (
              <div className="col-span-2">
                <span className="text-slate-400 block mb-1">Hidden Reason</span>
                <span className="font-medium text-amber-300">{request.hidden_reason}</span>
              </div>
            )}
          </div>

          {/* Document Previews */}
          <div className="pt-2 border-t border-dark-border/40">
            <span className="text-slate-400 block mb-3 font-semibold">
              Submitted Document Images (Click to preview)
            </span>
            {(() => {
              const isPassport = request.id_type?.toLowerCase() === "passport";
              const showBackSlot = !isPassport && Boolean(request.id_back_url);
              const documentSlots = [
                { key: "id_front_url" as const, label: "Upload ID (Front)" },
                ...(showBackSlot ? [{ key: "id_back_url" as const, label: "Upload ID (Back)" }] : []),
                { key: "selfie_url" as const, label: "Selfie with ID" },
              ];

              return (
                <div
                  className={`grid grid-cols-1 ${
                    documentSlots.length === 2 ? "sm:grid-cols-2" : "sm:grid-cols-3"
                  } gap-4`}
                >
                  {documentSlots.map((slot) => {
                    const url = request[slot.key];
                    return (
                      <div key={slot.key} className="space-y-1.5">
                        <span className="text-slate-400 text-[11px] block">{slot.label}</span>
                        {url ? (
                          <button
                            type="button"
                            onClick={() => setActiveImageSrc(url)}
                            aria-label={`View ${slot.label}`}
                            className="w-full h-36 rounded-xl border border-dark-borderLight hover:border-primary-lime transition-all overflow-hidden group cursor-pointer block relative bg-[#041c2e]"
                          >
                            {/* eslint-disable-next-line @next/next/no-img-element */}
                            <img
                              src={url}
                              alt={slot.label}
                              className="w-full h-full object-cover group-hover:scale-105 transition-transform"
                            />
                            <div className="absolute inset-0 bg-black/0 group-hover:bg-black/30 transition-colors flex items-center justify-center">
                              <span className="opacity-0 group-hover:opacity-100 transition-opacity bg-black/60 text-white text-[11px] px-3 py-1 rounded-lg">
                                🔍 Click to zoom
                              </span>
                            </div>
                          </button>
                        ) : (
                          <div className="w-full h-36 rounded-xl border border-dashed border-dark-borderLight flex flex-col items-center justify-center text-[11px] text-slate-500 bg-[#021424]/40 text-center px-2">
                            <span>
                              {request.files_purged
                                ? "Deleted / Purged from storage"
                                : "Not uploaded"}
                            </span>
                            {slot.key === "id_back_url" && !request.files_purged && (
                              <span className="text-[10px] text-slate-600 mt-1">
                                (Optional)
                              </span>
                            )}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              );
            })()}
          </div>
        </div>
      </div>

      {/* Action Buttons */}
      <div className="flex flex-wrap items-center gap-3 pt-2">
        {canReview && (
          <CustomButton
            title="Approve Verification"
            function={() => setPendingAction("approve")}
            variant="primary"
            icon={<span className="font-extrabold text-dark-main">✓</span>}
            className="!py-3 !px-6 font-bold !rounded-xl"
          />
        )}

        {request.status !== "rejected" && (
          <CustomButton
            title="Reject Verification"
            function={() => setPendingAction("reject")}
            variant="danger"
            icon={<span className="font-extrabold">✕</span>}
            className="!py-3 !px-6 font-bold !rounded-xl !bg-[#f83f45] !border-[#f83f45] !text-white"
          />
        )}

        <CustomButton
          title={request.is_hidden ? "Restore to Queue" : "Hide from Queue"}
          function={() => setPendingAction("hide")}
          variant="secondary"
          className="!py-3 !px-6 font-bold !rounded-xl"
        />

        {!isBlocked && (
          <CustomButton
            title="Ban Applicant"
            function={() => setPendingAction("ban")}
            variant="danger"
            className="!py-3 !px-6 font-bold !rounded-xl !bg-[#571818] !border-[#8a2424] !text-white"
          />
        )}

        {Boolean(request.files_purged) ? (
          <div className="flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-800/60 px-4 py-2 text-xs text-slate-400">
            <span>🗑️</span>
            <span>NID files purged from storage</span>
          </div>
        ) : (
          <CustomButton
            title="Delete NID Data"
            function={() => setPendingAction("delete_nid")}
            variant="danger"
            className="!py-3 !px-6 font-bold !rounded-xl !bg-[#571818] !border-[#8a2424] !text-white hover:!bg-[#6e1e1e]"
          />
        )}
      </div>

      {/* Confirm Warning Toaster Modal */}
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
          pendingAction === "reject"
            ? "Rejection reason"
            : pendingAction === "ban"
              ? "Ban reason"
              : "Reason"
        }
        reasonPlaceholder={
          pendingAction === "reject"
            ? "Explain what the applicant needs to correct"
            : pendingAction === "ban"
              ? "Record administrative reason for banning"
              : "Add an optional reason"
        }
        reasonRequired={needsReason}
      />

      {/* High-Resolution Document Photo Modal */}
      <IdPhotoModal
        isOpen={activeImageSrc !== null}
        onClose={() => setActiveImageSrc(null)}
        imageSrc={activeImageSrc ?? undefined}
      />
    </div>
  );
}

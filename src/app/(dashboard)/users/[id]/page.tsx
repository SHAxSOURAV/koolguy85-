"use client";

import React, { useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Image from "next/image";
import { App } from "antd";
import UserAvatar from "@/components/common/UserAvatar";
import UserDetailsCard from "@/components/users/UserDetailsCard";
import UserCommunityPostsTable from "@/components/users/UserCommunityPostsTable";
import UserTripsTable from "@/components/users/UserTripsTable";
import UserVerificationTab from "@/components/users/UserVerificationTab";
import CustomButton from "@/components/common/CustomButton";
import { ErrorState, SkeletonBlock } from "@/components/common/QueryStateView";
import { WarningToaster } from "@/components/toaster";
import {
  useGetUserByIdQuery,
  useUpdateUserStatusMutation,
  useUpdateUserVisibilityMutation,
} from "@/redux/features/users/usersApi";
import { getApiErrorMessage } from "@/utils/apiError";
import { formatDate, readDetail } from "@/utils/user";

type PendingAction = "block" | "hide" | null;

export default function UserDetailPage() {
  const router = useRouter();
  const params = useParams<{ id: string }>();
  const userId = params?.id ?? "";
  const { message } = App.useApp();

  const [activeTab, setActiveTab] = useState<"posts" | "trips" | "verification">("posts");
  const [pendingAction, setPendingAction] = useState<PendingAction>(null);
  const [reason, setReason] = useState("");

  const { data: user, isLoading, isError, error, refetch } = useGetUserByIdQuery(userId, {
    skip: !userId,
  });

  const [updateUserStatus, { isLoading: isUpdatingStatus }] = useUpdateUserStatusMutation();
  const [updateUserVisibility, { isLoading: isUpdatingVisibility }] =
    useUpdateUserVisibilityMutation();
  const isMutating = isUpdatingStatus || isUpdatingVisibility;

  const closeAction = () => {
    setPendingAction(null);
    setReason("");
  };

  const handleConfirm = async () => {
    if (!pendingAction || !user) return;

    try {
      if (pendingAction === "block") {
        const nextBlocked = !user.is_blocked;
        await updateUserStatus({
          userId: user.user_id,
          is_blocked: nextBlocked,
          reason: reason.trim() || undefined,
        }).unwrap();
        message.success(`Account ${nextBlocked ? "blocked" : "unblocked"}.`);
      } else {
        const nextHidden = !user.is_hidden;
        await updateUserVisibility({
          userId: user.user_id,
          is_hidden: nextHidden,
          reason: reason.trim() || undefined,
        }).unwrap();
        message.success(`Account ${nextHidden ? "hidden from" : "restored to"} the dashboard.`);
      }
      closeAction();
    } catch (err) {
      message.error(getApiErrorMessage(err, "The action could not be completed."));
    }
  };

  const backButton = (
    <div className="flex items-center gap-3 mb-2">
      <button
        onClick={() => router.back()}
        className="flex items-center gap-2 text-xl font-bold text-white hover:text-primary-lime transition-colors"
      >
        <span className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity">
          <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
        </span>
        <span>Users</span>
      </button>
    </div>
  );

  if (isLoading) {
    return (
      <div className="space-y-6">
        {backButton}
        <SkeletonBlock className="h-20 w-20 !rounded-2xl" />
        <SkeletonBlock className="h-64 !rounded-2xl" />
        <SkeletonBlock className="h-72 !rounded-2xl" />
      </div>
    );
  }

  if (isError || !user) {
    return (
      <div className="space-y-6">
        {backButton}
        <ErrorState
          message={getApiErrorMessage(error, "Could not load this user.")}
          onRetry={refetch}
        />
      </div>
    );
  }

  const resolvedName = readDetail(user.user_details, "full_name", "name", "user_name");
  const displayName = resolvedName === "—" ? user.email.split("@")[0] : resolvedName;
  const profilePicture = readDetail(user.user_details, "profile_picture", "avatar");

  const statusNote = user.is_blocked
    ? user.blocked_reason && `Blocked reason: ${user.blocked_reason}`
    : user.is_hidden
      ? user.hidden_reason && `Hidden reason: ${user.hidden_reason}`
      : null;

  const isHideAction = pendingAction === "hide";

  const city = readDetail(user.user_details, "city");
  const state = readDetail(user.user_details, "state");
  const rawAddress = readDetail(user.user_details, "address", "full_address", "location");
  const cityState =
    city !== "—" && state !== "—"
      ? `${city}, ${state}`
      : city !== "—"
        ? city
        : state !== "—"
          ? state
          : rawAddress !== "—"
            ? rawAddress
            : "—";

  const rawExperience = readDetail(
    user.user_details,
    "experience_level",
    "experience_label",
    "experience"
  );
  const resolvedExperience =
    rawExperience !== "—"
      ? rawExperience.charAt(0).toUpperCase() + rawExperience.slice(1).toLowerCase()
      : "—";

  const rawPhone = readDetail(user.user_details, "phone_number", "phone");
  const phoneNumber =
    rawPhone !== "—" && rawPhone.trim() !== "" && rawPhone !== "null"
      ? rawPhone.trim()
      : null;

  const favoriteFishing = Array.isArray(user.user_details?.favorite_fishing)
    ? (user.user_details?.favorite_fishing as string[])
    : null;

  return (
    <div className="space-y-6">
      {backButton}

      <UserAvatar
        name={displayName}
        size="lg"
        className="!h-20 !w-20 rounded-2xl text-lg"
        src={profilePicture !== "—" ? profilePicture : undefined}
      />

      <UserDetailsCard
        name={displayName}
        username={readDetail(user.user_details, "username", "user_name")}
        email={user.email}
        phoneNumber={phoneNumber}
        cityState={cityState}
        experienceLevel={resolvedExperience}
        favoriteFishing={favoriteFishing}
        joinedOn={formatDate(user.created_at)}
        verificationStatus={user.is_identity_verified ? "Verified" : "Unverified"}
        status={user.is_blocked ? "Blocked" : user.is_verified ? "Active" : "Pending"}
        note={statusNote || null}
      />

      <div className="flex items-center gap-6 border-b border-dark-border/60 pb-1">
        <button
          onClick={() => setActiveTab("posts")}
          className={`text-sm font-bold pb-3 relative transition-all ${
            activeTab === "posts" ? "text-primary-lime" : "text-slate-400 hover:text-white"
          }`}
        >
          Community Post {typeof user.stats?.total_posts === "number" ? `(${user.stats.total_posts})` : ""}
          {activeTab === "posts" && (
            <span className="absolute bottom-0 left-0 w-full h-0.5 bg-primary-lime rounded-full" />
          )}
        </button>
        <button
          onClick={() => setActiveTab("trips")}
          className={`text-sm font-bold pb-3 relative transition-all ${
            activeTab === "trips" ? "text-primary-lime" : "text-slate-400 hover:text-white"
          }`}
        >
          Trips {typeof user.stats?.total_trips === "number" ? `(${user.stats.total_trips})` : ""}
          {activeTab === "trips" && (
            <span className="absolute bottom-0 left-0 w-full h-0.5 bg-primary-lime rounded-full" />
          )}
        </button>
        <button
          onClick={() => setActiveTab("verification")}
          className={`text-sm font-bold pb-3 relative transition-all ${
            activeTab === "verification" ? "text-primary-lime" : "text-slate-400 hover:text-white"
          }`}
        >
          Verification ({typeof user.stats?.total_verifications === "number" ? user.stats.total_verifications : user.verification_info ? 1 : 0})
          {activeTab === "verification" && (
            <span className="absolute bottom-0 left-0 w-full h-0.5 bg-primary-lime rounded-full" />
          )}
        </button>
      </div>

      {activeTab === "posts" && (
        <UserCommunityPostsTable
          userId={user.user_id || userId}
          userName={displayName}
          userAvatar={profilePicture !== "—" ? profilePicture : undefined}
        />
      )}
      {activeTab === "trips" && (
        <UserTripsTable
          userId={user.user_id || userId}
          userName={displayName}
          userAvatar={profilePicture !== "—" ? profilePicture : undefined}
        />
      )}
      {activeTab === "verification" && (
        <UserVerificationTab
          userId={user.user_id || userId}
          userName={displayName}
          userEmail={user.email}
          userAvatar={profilePicture !== "—" ? profilePicture : undefined}
          isIdentityVerified={user.is_identity_verified}
          verificationInfo={user.verification_info}
          userDetails={user.user_details}
        />
      )}

      <div className="flex flex-wrap items-center gap-3 pt-4">
        {user.is_blocked ? (
          <CustomButton
            title="Unblock this User"
            function={() => setPendingAction("block")}
            variant="primary"
            icon={<Image src="/unblock-user.svg" alt="" width={17} height={17} />}
            className="!py-3.5 !px-7 font-bold !rounded-xl"
          />
        ) : (
          <CustomButton
            title="Block this User"
            function={() => setPendingAction("block")}
            variant="danger"
            icon={<Image src="/block-user.svg" alt="" width={17} height={17} />}
            className="!py-3.5 !px-7 font-bold !rounded-xl !bg-[#f83f45] !border-[#f83f45] !text-white"
          />
        )}

        <CustomButton
          title={user.is_hidden ? "Unhide from Dashboard" : "Hide from Dashboard"}
          function={() => setPendingAction("hide")}
          variant="secondary"
          className="!py-3.5 !px-7 font-bold !rounded-xl"
        />
      </div>

      <WarningToaster
        isOpen={pendingAction !== null}
        onClose={closeAction}
        onConfirm={handleConfirm}
        loading={isMutating}
        title={
          isHideAction
            ? user.is_hidden
              ? "Unhide Account !"
              : "Hide Account !"
            : user.is_blocked
              ? "Unblock Account !"
              : "Block Account !"
        }
        message={
          isHideAction
            ? user.is_hidden
              ? "This user will start appearing on the dashboard widgets again."
              : "This user will be hidden from the dashboard widgets. Their account stays active."
            : user.is_blocked
              ? "Are you sure you want to unblock this account? The user will regain access to the platform."
              : "Are you sure you want to block this account? The user will no longer be able to log in or access the platform."
        }
        withReason
        reasonValue={reason}
        onReasonChange={setReason}
        reasonPlaceholder="Add a short reason (optional)"
      />
    </div>
  );
}

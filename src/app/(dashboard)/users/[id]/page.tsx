"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import Image from "next/image";
import UserAvatar from "@/components/common/UserAvatar";
import UserDetailsCard from "@/components/users/UserDetailsCard";
import UserCommunityPostsTable from "@/components/users/UserCommunityPostsTable";
import UserTripsTable from "@/components/users/UserTripsTable";
import CustomButton from "@/components/common/CustomButton";
import { WarningToaster } from "@/components/toaster";
import { UserStatus } from "@/types";

export default function UserDetailPage() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState<"posts" | "trips">("posts");
  const [userStatus, setUserStatus] = useState<UserStatus>("Active");
  const [toasterOpen, setToasterOpen] = useState(false);

  const handleToggleBlock = () => {
    setUserStatus(userStatus === "Active" ? "Blocked" : "Active");
    setToasterOpen(false);
  };

  return (
    <div className="space-y-6">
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

      <UserAvatar
        name="Roberts Junior"
        size="lg"
        className="!h-20 !w-20 rounded-2xl text-lg"
        src="https://img.freepik.com/free-photo/handsome-young-man-with-new-stylish-haircut_176420-19637.jpg"
      />

      <UserDetailsCard
        name="Roberts Junior"
        username="@John Alex"
        email="robert@canaletto.com"
        address="Maple Street, New York"
        experienceLevel="Beginner"
        joinedOn="14 July 2025"
        verificationStatus={userStatus === "Active" ? "Verified" : "Unverified"}
        status={userStatus}
      />

      <div className="flex items-center gap-6 border-b border-dark-border/60 pb-1">
        <button
          onClick={() => setActiveTab("posts")}
          className={`text-sm font-bold pb-3 relative transition-all ${
            activeTab === "posts" ? "text-primary-lime" : "text-slate-400 hover:text-white"
          }`}
        >
          Community Post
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
          Trips
          {activeTab === "trips" && (
            <span className="absolute bottom-0 left-0 w-full h-0.5 bg-primary-lime rounded-full" />
          )}
        </button>
      </div>

      {activeTab === "posts" ? <UserCommunityPostsTable /> : <UserTripsTable />}

      <div className="pt-4">
        {userStatus === "Active" ? (
          <CustomButton
            title="Block this User"
            function={() => setToasterOpen(true)}
            variant="danger"
            icon={<Image src="/block-user.svg" alt="" width={17} height={17} />}
            className="!py-3.5 !px-7 font-bold !rounded-xl !bg-[#f83f45] !border-[#f83f45] !text-white"
          />
        ) : (
          <CustomButton
            title="Unblock this User"
            function={() => setToasterOpen(true)}
            variant="primary"
            icon={<Image src="/unblock-user.svg" alt="" width={17} height={17} />}
            className="!py-3.5 !px-7 font-bold !rounded-xl"
          />
        )}
      </div>

      <WarningToaster
        isOpen={toasterOpen}
        onClose={() => setToasterOpen(false)}
        onConfirm={handleToggleBlock}
        title={userStatus === "Active" ? "Block Account !" : "Unblock Account !"}
        message={
          userStatus === "Active"
            ? "Are you sure you want to block this account? The user will no longer be able to log in or access the platform."
            : "Are you sure you want to unblock this account? The user will regain access to the platform."
        }
      />
    </div>
  );
}

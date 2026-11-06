"use client";

import React, { useEffect, useState } from "react";
import { Modal, Switch, App } from "antd";
import UserAvatar from "@/components/common/UserAvatar";
import { SearchIcon } from "@/components/icons/HeaderIcons";
import {
  useGetSubscriptionUsersQuery,
  useGrantSubscriptionMutation,
} from "@/redux/features/subscription/subscriptionApi";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import { getApiErrorMessage } from "@/utils/apiError";
import type { AdminSubscriptionUserItem } from "@/types/subscription";

interface GrantSubscriptionModalProps {
  isOpen: boolean;
  onClose: () => void;
  selectedUser?: AdminSubscriptionUserItem | null;
}

const PRESET_DURATIONS = [
  { label: "14 Days", sublabel: "Trial", days: 14 },
  { label: "30 Days", sublabel: "1 Month", days: 30 },
  { label: "90 Days", sublabel: "3 Months", days: 90 },
  { label: "365 Days", sublabel: "1 Year", days: 365 },
];

export default function GrantSubscriptionModal({
  isOpen,
  onClose,
  selectedUser,
}: GrantSubscriptionModalProps) {
  const { message } = App.useApp();
  const [grantSubscription, { isLoading }] = useGrantSubscriptionMutation();

  // Multi-user selection state
  const [selectedUsers, setSelectedUsers] = useState<AdminSubscriptionUserItem[]>([]);
  const [userSearch, setUserSearch] = useState("");
  const debouncedSearch = useDebouncedValue(userSearch, 300);

  // Duration & settings
  const [isLifetime, setIsLifetime] = useState(false);
  const [days, setDays] = useState<number>(30);
  const [reason, setReason] = useState("");

  // Search users API (searches across name, username, and email)
  const { data: searchResults, isFetching: isSearching } = useGetSubscriptionUsersQuery(
    { search: debouncedSearch.trim() || undefined, page_size: 10, status: "all" },
    { skip: !isOpen || !debouncedSearch.trim() }
  );

  useEffect(() => {
    if (selectedUser) {
      setSelectedUsers([selectedUser]);
    } else {
      setSelectedUsers([]);
    }
    setUserSearch("");
    setIsLifetime(false);
    setDays(30);
    setReason("");
  }, [selectedUser, isOpen]);

  const handleToggleSelectUser = (user: AdminSubscriptionUserItem) => {
    const exists = selectedUsers.some((u) => u.user_id === user.user_id);
    if (exists) {
      setSelectedUsers(selectedUsers.filter((u) => u.user_id !== user.user_id));
    } else {
      setSelectedUsers([...selectedUsers, user]);
      setUserSearch("");
    }
  };

  const handleRemoveUser = (userId: string) => {
    setSelectedUsers(selectedUsers.filter((u) => u.user_id !== userId));
  };

  const handleSubmit = async () => {
    if (selectedUsers.length === 0) {
      message.error("Please search and select at least one user.");
      return;
    }

    try {
      const userIds = selectedUsers.map((u) => u.user_id);
      await grantSubscription({
        user_ids: userIds,
        days: isLifetime ? undefined : days,
        is_lifetime: isLifetime,
        tier: isLifetime ? "lifetime" : "vip",
        reason: reason.trim() || undefined,
      }).unwrap();

      message.success(
        selectedUsers.length === 1
          ? `Subscription access granted to ${selectedUsers[0].full_name || selectedUsers[0].email}!`
          : `Subscription access granted to ${selectedUsers.length} users!`
      );
      onClose();
    } catch (error) {
      message.error(getApiErrorMessage(error, "Failed to grant subscription access."));
    }
  };

  const getButtonTitle = () => {
    const count = selectedUsers.length;
    if (count === 0) return "Select User(s)";
    if (isLifetime) return count === 1 ? "Grant Lifetime Access (1 User)" : `Grant Lifetime Access (${count} Users)`;
    return count === 1 ? `Grant ${days} Days Access (1 User)` : `Grant ${days} Days Access (${count} Users)`;
  };

  return (
    <Modal
      open={isOpen}
      onCancel={onClose}
      footer={null}
      centered
      closable={false}
      width={480}
      className="warning-toaster-modal"
    >
      <div className="bg-[#041c2e] border border-dark-borderLight rounded-2xl p-6 shadow-none text-slate-200">
        {/* Header Icon */}
        <div className="w-12 h-12 rounded-xl bg-[#0c4728] border border-[#16693d] flex items-center justify-center mx-auto mb-3 text-[#2ce67a]">
          <svg className="w-6 h-6" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
            <path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" />
          </svg>
        </div>

        <h3 className="text-xl font-bold text-white tracking-wide text-center mb-1">
          Grant Subscription Access
        </h3>
        <p className="text-xs text-slate-300 leading-relaxed text-center mb-5 px-2">
          Select one or multiple users by name, username, or email to grant access.
        </p>

        <div className="space-y-4 text-left">
          {/* User Search & Selection: Single Unified Tag-Input Box */}
          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-1.5">
              Search & Select Users <span className="text-[#ff5252]">*</span>
            </label>

            <div className="relative">
              <div className="flex flex-wrap items-center gap-1.5 bg-[#021424] border border-[#0a3452] focus-within:border-primary-lime rounded-xl p-2 min-h-[46px] transition-colors">
                {/* Selected User Chips */}
                {selectedUsers.map((user) => (
                  <span
                    key={user.user_id}
                    className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-[#082e4a] border border-[#0d456f] text-white shadow-sm"
                  >
                    <UserAvatar
                      name={user.full_name || user.username || user.email}
                      src={user.profile_picture || undefined}
                      size="sm"
                      className="!w-4 !h-4 !text-[9px]"
                    />
                    <span className="truncate max-w-[130px]">
                      {user.full_name || user.username || user.email.split("@")[0]}
                    </span>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleRemoveUser(user.user_id);
                      }}
                      className="w-3.5 h-3.5 rounded-full hover:bg-white/10 flex items-center justify-center text-slate-400 hover:text-[#ff5252] transition-colors text-xs ml-0.5"
                      title="Remove"
                    >
                      ✕
                    </button>
                  </span>
                ))}

                {/* Inline Search Input */}
                <div className="flex items-center gap-1.5 flex-1 min-w-[160px] h-7">
                  <SearchIcon className="w-3.5 h-3.5 text-slate-400 ml-1 shrink-0" />
                  <input
                    type="text"
                    placeholder={
                      selectedUsers.length === 0
                        ? "Search user by name, username, or email..."
                        : "Add another user..."
                    }
                    value={userSearch}
                    onChange={(e) => setUserSearch(e.target.value)}
                    className="w-full bg-transparent text-white text-xs placeholder:text-slate-500 outline-none"
                  />
                  {isSearching && (
                    <div className="w-3.5 h-3.5 border-2 border-primary-lime border-t-transparent rounded-full animate-spin shrink-0 mr-1" />
                  )}
                </div>
              </div>

              {/* Search Results Dropdown */}
              {userSearch.trim() && (
                <div className="absolute top-full mt-1.5 left-0 right-0 z-50 bg-[#021424] border border-[#0a3452] rounded-xl p-1.5 shadow-2xl max-h-52 overflow-y-auto">
                  {searchResults?.users && searchResults.users.length > 0 ? (
                    searchResults.users.map((user) => {
                      const isSelected = selectedUsers.some((u) => u.user_id === user.user_id);
                      return (
                        <div
                          key={user.user_id}
                          onClick={() => handleToggleSelectUser(user)}
                          className={`flex items-center justify-between p-2 rounded-lg cursor-pointer transition-colors text-xs ${
                            isSelected
                              ? "bg-[#082e4a] text-primary-lime"
                              : "hover:bg-[#041c2e] text-slate-300"
                          }`}
                        >
                          <div className="flex items-center gap-2 min-w-0">
                            <UserAvatar
                              name={user.full_name || user.username || user.email}
                              src={user.profile_picture || undefined}
                              size="sm"
                            />
                            <div className="flex flex-col min-w-0">
                              <span className="font-semibold text-white truncate text-xs">
                                {user.full_name || user.username || user.email.split("@")[0]}
                              </span>
                              <span className="text-[11px] text-slate-400 truncate">
                                {user.username ? `@${user.username} • ` : ""}
                                {user.email}
                              </span>
                            </div>
                          </div>
                          <span
                            className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                              isSelected
                                ? "bg-primary-lime/20 text-primary-lime"
                                : "bg-slate-800 text-slate-400"
                            }`}
                          >
                            {isSelected ? "✓ Selected" : "+ Add"}
                          </span>
                        </div>
                      );
                    })
                  ) : (
                    <div className="p-3 text-center text-xs text-slate-500">
                      {isSearching ? "Searching..." : "No matching users found"}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Lifetime VIP Switch Box */}
          <div
            className={`flex items-center justify-between p-3 rounded-xl border transition-all ${
              isLifetime
                ? "bg-[#082e4a]/60 border-primary-lime shadow-[0_0_12px_rgba(122,201,37,0.1)]"
                : "bg-[#021424] border-[#0a3452]"
            }`}
          >
            <div>
              <span className="text-xs font-semibold text-white block">Lifetime VIP Access</span>
              <span className="text-[11px] text-slate-400">Permanent entitlement without expiration</span>
            </div>
            <Switch
              checked={isLifetime}
              onChange={setIsLifetime}
              className={isLifetime ? "!bg-primary-lime" : "!bg-slate-700"}
            />
          </div>

          {/* Duration Selector (Hidden when Lifetime is Active) */}
          {!isLifetime && (
            <div className="space-y-2">
              <label className="block text-xs font-semibold text-slate-300">
                Access Duration
              </label>

              {/* 4 Clean Preset Pills in 1 Row */}
              <div className="grid grid-cols-4 gap-2">
                {PRESET_DURATIONS.map((preset) => {
                  const isSelected = days === preset.days;
                  return (
                    <button
                      key={preset.days}
                      type="button"
                      onClick={() => setDays(preset.days)}
                      className={`py-2 px-1 text-center rounded-xl text-xs font-bold transition-all border ${
                        isSelected
                          ? "bg-[#082e4a] text-primary-lime border-primary-lime shadow-[0_0_10px_rgba(122,201,37,0.15)]"
                          : "bg-[#021424] text-slate-300 border-[#0a3452] hover:border-[#0d456f] hover:text-white"
                      }`}
                    >
                      <div className="leading-tight">{preset.label}</div>
                      <div className="text-[10px] text-slate-400 font-normal mt-0.5">{preset.sublabel}</div>
                    </button>
                  );
                })}
              </div>

              {/* Custom Duration Input */}
              <div className="relative flex items-center">
                <input
                  type="number"
                  min={1}
                  max={3650}
                  value={days}
                  onChange={(e) => {
                    const val = parseInt(e.target.value, 10);
                    if (!isNaN(val) && val > 0) setDays(val);
                  }}
                  placeholder="Custom days..."
                  className="w-full bg-[#021424] border border-[#0a3452] focus:border-primary-lime rounded-xl px-3.5 py-2 text-xs text-white outline-none pr-14 transition-colors"
                />
                <span className="absolute right-3.5 text-xs font-semibold text-slate-400 pointer-events-none">
                  Days
                </span>
              </div>
            </div>
          )}

          {/* Reason / Note */}
          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-1.5">
              Audit Note / Reason <span className="text-slate-500 font-normal">(Optional)</span>
            </label>
            <textarea
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="e.g. Beta tester reward, VIP compensation, or promotion"
              rows={2}
              className="w-full resize-none rounded-xl border border-[#0a3452] bg-[#021424] px-3.5 py-2 text-xs text-white placeholder-slate-500 outline-none focus:border-primary-lime transition-colors"
            />
          </div>
        </div>

        {/* Action Buttons: Clean Cancel & Solid Lime Grant Button */}
        <div className="flex items-center gap-3 mt-6">
          <button
            type="button"
            onClick={onClose}
            className="w-1/3 py-2.5 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-xs font-semibold text-slate-300 hover:text-white hover:bg-[#082e4a] transition-all"
          >
            Cancel
          </button>
          <button
            type="button"
            disabled={selectedUsers.length === 0 || isLoading}
            onClick={handleSubmit}
            className="flex-1 py-2.5 px-4 rounded-xl bg-primary-lime text-[#020d18] text-xs font-black hover:bg-[#8ee62e] transition-all disabled:opacity-40 disabled:cursor-not-allowed shadow-[0_0_15px_rgba(122,201,37,0.25)] flex items-center justify-center gap-2"
          >
            {isLoading && (
              <span className="w-3.5 h-3.5 border-2 border-[#020d18] border-t-transparent rounded-full animate-spin" />
            )}
            <span>{getButtonTitle()}</span>
          </button>
        </div>
      </div>
    </Modal>
  );
}

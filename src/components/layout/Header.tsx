"use client";

import React from "react";
import Link from "next/link";
import Image from "next/image";
import { MenuIcon } from "@/components/icons/HeaderIcons";
import UserAvatar from "@/components/common/UserAvatar";
import { useAppSelector } from "@/redux/hooks";
import { useGetAdminProfileQuery } from "@/redux/features/profile/profileApi";
import { useGetNotificationsQuery } from "@/redux/features/notifications/notificationsApi";

interface HeaderProps {
  onToggleMobileMenu: () => void;
  isSidebarCollapsed?: boolean;
  onToggleSidebar?: () => void;
}

export default function Header({ onToggleMobileMenu, isSidebarCollapsed, onToggleSidebar }: HeaderProps) {
  const authUser = useAppSelector((state) => state.auth.user);
  // Cached app-wide: the profile page shares this exact query result.
  const { data: profile } = useGetAdminProfileQuery(undefined, { skip: !authUser });

  // Smallest page the API allows: we only need `unread_count` off the envelope.
  const { data: notifications } = useGetNotificationsQuery(
    { page: 1, size: 1 },
    { skip: !authUser }
  );
  const unreadCount = notifications?.unread_count ?? 0;

  const displayName =
    profile?.full_name?.trim() || authUser?.email?.split("@")[0] || "Admin";
  const displayRole = profile?.role || authUser?.role || "Admin";

  return (
    <header className="h-20 bg-dark-main border-b border-dark-border/60 px-4 sm:px-8 flex items-center justify-between sticky top-0 z-30 ">
      <div className="flex items-center gap-3">
        {/* Mobile Menu Toggle */}
        <button
          onClick={onToggleMobileMenu}
          className="lg:hidden p-2.5 rounded-xl bg-dark-card border border-dark-borderLight text-primary-lime hover:bg-dark-hover transition-all"
          title="Toggle Mobile Navigation"
        >
          <MenuIcon className="w-5 h-5" />
        </button>

        {/* Desktop Sidebar Toggle */}
        <button
          onClick={onToggleSidebar}
          className="hidden lg:flex items-center justify-center transition-all"
          title={isSidebarCollapsed ? "Expand Sidebar" : "Collapse Sidebar"}
        >
          <Image
            src="/collapse-expand.svg"
            alt="Toggle Sidebar"
            width={36}
            height={36}
            className={`transition-transform duration-300 ${isSidebarCollapsed ? "rotate-180" : ""}`}
          />
        </button>
      </div>

      <div className="flex items-center gap-4">
        <Link
          href="/notifications"
          className="relative w-10 h-10 rounded-xl bg-dark-card border border-dark-borderLight flex items-center justify-center text-primary-lime hover:bg-dark-hover transition-all"
        >
          <Image src="/notification.svg" alt="Notifications" width={20} height={20} className="w-10 h-10" />
          {unreadCount > 0 && (
            <span
              aria-label={`${unreadCount} unread notifications`}
              className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-[#ff5252] text-white text-[10px] font-extrabold flex items-center justify-center border border-dark-main"
            >
              {unreadCount > 99 ? "99+" : unreadCount}
            </span>
          )}
        </Link>

        <div className="flex items-center gap-3 bg-dark-card border border-dark-borderLight px-3 py-1.5 rounded-xl">
          <UserAvatar
            name={displayName}
            size="sm"
            src={profile?.profile_picture || undefined}
            initials={profile?.initials}
          />
          <div className="hidden sm:flex flex-col">
            <span className="text-xs font-bold text-white leading-tight capitalize">
              {displayName}
            </span>
            <span className="text-[10px] font-semibold text-primary-lime ">
              + {displayRole}
            </span>
          </div>
        </div>
      </div>
    </header>
  );
}

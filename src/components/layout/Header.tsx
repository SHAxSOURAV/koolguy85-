"use client";

import React from "react";
import Link from "next/link";
import Image from "next/image";
import { MenuIcon } from "@/components/icons/HeaderIcons";
import UserAvatar from "@/components/common/UserAvatar";

interface HeaderProps {
  onToggleMobileMenu: () => void;
  isSidebarCollapsed?: boolean;
  onToggleSidebar?: () => void;
}

export default function Header({ onToggleMobileMenu, isSidebarCollapsed, onToggleSidebar }: HeaderProps) {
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
        </Link>

        <div className="flex items-center gap-3 bg-dark-card border border-dark-borderLight px-3 py-1.5 rounded-xl">
          <UserAvatar name="Roberts Junior" size="sm" />
          <div className="hidden sm:flex flex-col">
            <span className="text-xs font-bold text-white leading-tight">
              Roberts Junior
            </span>
            <span className="text-[10px] font-semibold text-primary-lime ">
              + Admin
            </span>
          </div>
        </div>
      </div>
    </header>
  );
}

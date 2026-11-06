"use client";

import React, { useState } from "react";
import LogoIcon from "@/components/icons/LogoIcon";
import SidebarNav from "@/components/layout/SidebarNav";
import CustomButton from "@/components/common/CustomButton";
import Image from "next/image";
import { WarningToaster } from "@/components/toaster";
import { useLogout } from "@/hooks/useLogout";

interface SidebarProps {
  isCollapsed?: boolean;
}

export default function Sidebar({ isCollapsed = false }: SidebarProps) {
  const [isLogoutModalOpen, setIsLogoutModalOpen] = useState(false);
  const { handleLogout, isLoggingOut } = useLogout();

  const handleConfirmLogout = async () => {
    setIsLogoutModalOpen(false);
    await handleLogout();
  };

  return (
    <aside className={`hidden lg:flex flex-col justify-between bg-dark-main border-r border-dark-border h-screen sticky top-0 shrink-0 pb-6 transition-all duration-300 ${isCollapsed ? 'w-20' : 'w-64'}`}>
      <div className="flex flex-col">
        <div className="h-20 px-4 border-b border-dark-border/60 flex items-center justify-center">
          <div className="transition-all duration-300 flex items-center justify-center w-full">
            <LogoIcon isCollapsed={isCollapsed} />
          </div>
        </div>
        <div className="mt-4">
          <SidebarNav isCollapsed={isCollapsed} />
        </div>
      </div>

      <div className="px-4 pt-4 border-t border-dark-border/40">
        <CustomButton
          title={isCollapsed ? "" : "Log Out"}
          function={() => setIsLogoutModalOpen(true)}
          variant="danger"
          icon={<Image src="/logout.svg" alt="Logout" width={20} height={20} className="w-5 h-5 shrink-0" />}
          fullWidth
          className={`py-3 rounded-xl font-bold hover:!text-white ${isCollapsed ? '!px-0 justify-center' : ''}`}
        />
      </div>

      <WarningToaster
        isOpen={isLogoutModalOpen}
        onClose={() => setIsLogoutModalOpen(false)}
        onConfirm={handleConfirmLogout}
        loading={isLoggingOut}
        title="Log Out !"
        message="Are you sure you want to log out of the admin dashboard? You will need to log in again to access the system."
      />
    </aside>
  );
}

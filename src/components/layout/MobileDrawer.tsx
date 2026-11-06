"use client";

import React, { useState } from "react";
import LogoIcon from "@/components/icons/LogoIcon";
import SidebarNav from "@/components/layout/SidebarNav";
import CustomButton from "@/components/common/CustomButton";
import { LogoutIcon } from "@/components/icons/NavIcons";
import { CloseIcon } from "@/components/icons/HeaderIcons";
import { WarningToaster } from "@/components/toaster";
import { useLogout } from "@/hooks/useLogout";

interface MobileDrawerProps {
  isOpen: boolean;
  onClose: () => void;
}

export default function MobileDrawer({ isOpen, onClose }: MobileDrawerProps) {
  const [isLogoutModalOpen, setIsLogoutModalOpen] = useState(false);
  const { handleLogout, isLoggingOut } = useLogout();

  if (!isOpen && !isLogoutModalOpen) return null;

  const handleConfirmLogout = async () => {
    setIsLogoutModalOpen(false);
    onClose();
    await handleLogout();
  };

  return (
    <div className={`fixed inset-0 z-50 lg:hidden flex ${!isOpen && isLogoutModalOpen ? 'pointer-events-none' : ''}`}>
      <div
        className={`fixed inset-0 bg-black/70 backdrop-blur-xs transition-opacity ${isOpen ? 'opacity-100' : 'opacity-0 pointer-events-none'}`}
        onClick={onClose}
      />

      <div className={`relative z-10 w-72 bg-dark-main border-r border-dark-border h-full flex flex-col justify-between p-4 transition-transform duration-300 ${isOpen ? 'translate-x-0' : '-translate-x-full'}`}>
        <div>
          <div className="flex items-center justify-between pb-4 border-b border-dark-border/40 mb-2">
            <LogoIcon />
            <button
              onClick={onClose}
              className="p-2 rounded-xl text-slate-400 hover:text-white"
            >
              <CloseIcon className="w-5 h-5" />
            </button>
          </div>
          <SidebarNav onItemClick={onClose} />
        </div>

        <div className="pt-4 border-t border-dark-border/40">
          <CustomButton
            title="Log Out"
            function={() => setIsLogoutModalOpen(true)}
            variant="danger"
            icon={<LogoutIcon className="w-5 h-5" />}
            fullWidth
            className="py-3 rounded-xl font-bold hover:!text-white"
          />
        </div>
      </div>

      <div className="pointer-events-auto">
        <WarningToaster
          isOpen={isLogoutModalOpen}
          onClose={() => setIsLogoutModalOpen(false)}
          onConfirm={handleConfirmLogout}
          loading={isLoggingOut}
          title="Log Out !"
          message="Are you sure you want to log out of the admin dashboard? You will need to log in again to access the system."
        />
      </div>
    </div>
  );
}

"use client";

import React, { useEffect, useState } from "react";
import Sidebar from "@/components/layout/Sidebar";
import Header from "@/components/layout/Header";
import MobileDrawer from "@/components/layout/MobileDrawer";
import DashboardContentSkeleton from "@/components/common/DashboardContentSkeleton";
import { useAppDispatch, useAppSelector } from "@/redux/hooks";
import { logout } from "@/redux/features/auth/authSlice";
import { clearAuth, decodeJwtRole, isAdminRole } from "@/utils/authStorage";

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const dispatch = useAppDispatch();
  const { user, accessToken, hydrated } = useAppSelector((state) => state.auth);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
  const [isHydrated, setIsHydrated] = useState(false);

  useEffect(() => {
    setIsHydrated(true);
  }, []);

  useEffect(() => {
    if (!hydrated) return;
    const role = user?.role || decodeJwtRole(accessToken);
    if (role && !isAdminRole(role)) {
      dispatch(logout());
      clearAuth();
      window.location.replace("/login?error=unauthorized");
    }
  }, [hydrated, user, accessToken, dispatch]);

  return (
    <div className="flex min-h-screen bg-dark-main">
      <Sidebar isCollapsed={isSidebarCollapsed} />
      <MobileDrawer
        isOpen={mobileMenuOpen}
        onClose={() => setMobileMenuOpen(false)}
      />

      <div className="flex-1 flex flex-col min-w-0">
        <Header 
          onToggleMobileMenu={() => setMobileMenuOpen(true)} 
          isSidebarCollapsed={isSidebarCollapsed}
          onToggleSidebar={() => setIsSidebarCollapsed(!isSidebarCollapsed)}
        />
        <main className="flex-1 p-4 sm:p-6 lg:p-8 w-full mx-auto">
          {isHydrated ? children : <DashboardContentSkeleton />}
        </main>
      </div>
    </div>
  );
}

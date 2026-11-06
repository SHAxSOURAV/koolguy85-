"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { NAV_ITEMS } from "@/constants/navigation";
import Image from "next/image";

export default function SidebarNav({ onItemClick, isCollapsed = false }: { onItemClick?: () => void, isCollapsed?: boolean }) {
  const rawPathname = usePathname();
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  const pathname = mounted ? rawPathname || "" : "";

  const getIcon = (iconName: string, isActive: boolean) => {
    const className = `w-5 h-5 shrink-0 transition-opacity ${
      isActive ? "opacity-100" : "opacity-70 group-hover:opacity-100"
    }`;
    let src = "/dashboard.svg";
    switch (iconName) {
      case "dashboard": src = "/dashboard.svg"; break;
      case "users": src = "/user.svg"; break;
      case "subscriptions": src = "/subscription.svg"; break;
      case "verification": src = "/verfication.svg"; break;
      case "reported-posts": src = "/reported-post.svg"; break;
      case "advertisement": src = "/advertisement.svg"; break;
      case "support": src = "/help-support.svg"; break;
      case "terms-conditions": src = "/terms-condition.svg"; break;
      case "privacy-policy": src = "/privacy-policy.svg"; break;
      case "legal-info": src = "/legal.svg"; break;
      case "profile": src = "/profile-setting.svg"; break;
      default: src = "/dashboard.svg"; break;
    }
    
    return <Image src={src} alt={iconName} width={20} height={20} className={className} />;
  };

  return (
    <nav className="flex flex-col gap-1 px-3 py-4 overflow-y-auto overflow-x-hidden max-h-[calc(100vh-180px)]">
      {NAV_ITEMS.map((item) => {
        const isActive = pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href));
        return (
          <Link
            key={item.key}
            href={item.href}
            onClick={onItemClick}
            title={isCollapsed ? item.label : undefined}
            className={`
              group flex items-center py-3 rounded-xl text-sm font-semibold transition-all duration-200 whitespace-nowrap
              ${isCollapsed ? 'px-0 justify-center gap-0' : 'px-4 gap-3'}
              ${
                isActive
                  ? "bg-gradient-to-r from-[#74bf22] to-[#009ce3] text-white hover:text-white font-bold shadow-none"
                  : "text-slate-300 hover:text-white hover:bg-dark-hover"
              }
            `}
          >
            {getIcon(item.icon, isActive)}
            <span className={`transition-all duration-300 overflow-hidden ${isCollapsed ? 'w-0 opacity-0' : 'w-auto opacity-100'}`}>
              {item.label}
            </span>
          </Link>
        );
      })}
    </nav>
  );
}

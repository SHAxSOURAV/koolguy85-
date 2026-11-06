import React from "react";

interface UserAvatarProps {
  name: string;
  size?: "sm" | "md" | "lg" | "xl";
  className?: string;
  src?: string;
  /** Pre-computed badge from the API; falls back to initials derived from `name`. */
  initials?: string | null;
}

export default function UserAvatar({
  name,
  size = "md",
  className = "",
  src,
  initials,
}: UserAvatarProps) {
  const getInitials = (n: string) => {
    if (initials?.trim()) return initials.trim().toUpperCase();
    const parts = n.trim().split(/\s+/).filter(Boolean);
    if (parts.length === 0) return "??";
    if (parts.length >= 2) return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
    return n.slice(0, 2).toUpperCase();
  };

  const getSizeClasses = () => {
    switch (size) {
      case "sm":
        return "w-8 h-8 text-xs";
      case "lg":
        return "w-12 h-12 text-base";
      case "xl":
        return "w-24 h-24 text-2xl";
      case "md":
      default:
        return "w-10 h-10 text-sm";
    }
  };

  return (
    <div
      className={`rounded-full bg-gradient-to-tr from-[#08304e] to-[#0f4b7a] border border-[#166099] flex items-center justify-center font-bold text-primary-lime overflow-hidden shrink-0 ${getSizeClasses()} ${className}`}
    >
      {src ? (
        <img src={src} alt={name} className="w-full h-full object-cover" />
      ) : (
        getInitials(name)
      )}
    </div>
  );
}

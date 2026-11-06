"use client";

import React from "react";
import Link from "next/link";
import { CustomButtonProps } from "@/types";

export default function CustomButton({
  title,
  function: fn,
  onClick,
  href,
  variant = "primary",
  icon,
  disabled = false,
  fullWidth = false,
  className = "",
  type = "button",
  loading = false,
}: CustomButtonProps) {
  const handleClick = () => {
    if (disabled || loading) return;
    if (fn) fn();
    if (onClick) onClick();
  };

  const getVariantStyles = () => {
    switch (variant) {
      case "primary":
        return "bg-gradient-to-r from-[#74bf22] to-[#009ce3] text-white font-bold hover:opacity-90 active:scale-[0.98]";
      case "secondary":
        return "bg-dark-hover border border-dark-borderLight text-white font-medium hover:bg-dark-border hover:border-primary-lime/40";
      case "danger":
        return "bg-[#3d161a] border border-[#7a2228] text-[#ff5252] font-medium hover:bg-[#541c22]";
      case "outline":
        return "bg-transparent border border-primary-lime text-primary-lime font-medium hover:bg-primary-lime/10";
      case "ghost":
        return "bg-transparent text-slate-300 hover:text-white hover:bg-dark-hover";
      default:
        return "bg-gradient-to-r from-[#74bf22] to-[#009ce3] text-dark-main font-bold";
    }
  };

  const baseClasses = `
    relative inline-flex items-center justify-center gap-2 py-3 px-5 
    rounded-xl text-sm transition-all duration-200 shadow-none cursor-pointer
    disabled:opacity-50 disabled:cursor-not-allowed 
    ${fullWidth ? "w-full" : "w-auto"}
    ${getVariantStyles()}
    ${className}
  `;

  const content = (
    <>
      {loading ? (
        <div className="w-5 h-5 border-2 border-current border-t-transparent rounded-full animate-spin" />
      ) : (
        <>
          {icon && <span className="inline-flex shrink-0">{icon}</span>}
          {title && <span>{title}</span>}
        </>
      )}
    </>
  );

  if (href && !disabled && !loading) {
    return (
      <Link href={href} className={baseClasses}>
        {content}
      </Link>
    );
  }

  return (
    <button
      type={type}
      onClick={handleClick}
      disabled={disabled || loading}
      className={baseClasses}
    >
      {content}
    </button>
  );
}

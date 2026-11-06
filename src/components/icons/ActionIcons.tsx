import React from "react";

interface IconProps {
  className?: string;
  size?: number;
}

export function TrendUpIcon({ className = "w-4 h-4", size = 16 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="#2ce67a" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className}>
      <polyline points="23 6 13.5 15.5 8.5 10.5 1 18" />
      <polyline points="17 6 23 6 23 12" />
    </svg>
  );
}

export function TrendDownIcon({ className = "w-4 h-4", size = 16 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="#ff5252" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className}>
      <polyline points="23 18 13.5 8.5 8.5 13.5 1 6" />
      <polyline points="17 18 23 18 23 12" />
    </svg>
  );
}

export function UserDetailIcon({ className = "w-4 h-4", size = 16 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className={className}>
      <path d="M12.9167 9.16669C12.9167 10.7775 11.6109 12.0834 10.0001 12.0834C8.38925 12.0834 7.08341 10.7775 7.08341 9.16669C7.08341 7.55586 8.38925 6.25002 10.0001 6.25002C11.6109 6.25002 12.9167 7.55586 12.9167 9.16669Z" />
      <path d="M17.5 9.16667C17.5 9.16667 14.5833 14.1667 10 14.1667C5.41667 14.1667 2.5 9.16667 2.5 9.16667C2.5 9.16667 5.41667 4.16667 10 4.16667C14.5833 4.16667 17.5 9.16667 17.5 9.16667Z" />
    </svg>
  );
}

export function UserBlockIcon({ className = "w-4 h-4", size = 16 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className={className}>
      <path d="M6.25 15C6.25 12.9289 7.92893 11.25 10 11.25C12.0711 11.25 13.75 12.9289 13.75 15" />
      <path d="M10 8.75C11.3807 8.75 12.5 7.63071 12.5 6.25C12.5 4.86929 11.3807 3.75 10 3.75C8.61929 3.75 7.5 4.86929 7.5 6.25C7.5 7.63071 8.61929 8.75 10 8.75Z" />
      <path d="M15 2.5L2.5 15" />
    </svg>
  );
}

export function CheckIcon({ className = "w-4 h-4", size = 16 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className={className}>
      <path d="M13.75 7.08331L8.24996 12.5833L6.25 10.5833" />
    </svg>
  );
}

export function CrossIcon({ className = "w-4 h-4", size = 16 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className}>
      <circle cx="12" cy="12" r="10" />
      <line x1="15" y1="9" x2="9" y2="15" />
      <line x1="9" y1="9" x2="15" y2="15" />
    </svg>
  );
}

export function EyeIcon({ className = "w-5 h-5", size = 20 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className={className}>
      <path d="M12.9167 9.16669C12.9167 10.7775 11.6109 12.0834 10.0001 12.0834C8.38925 12.0834 7.08341 10.7775 7.08341 9.16669C7.08341 7.55586 8.38925 6.25002 10.0001 6.25002C11.6109 6.25002 12.9167 7.55586 12.9167 9.16669Z" />
      <path d="M17.5 9.16667C17.5 9.16667 14.5833 14.1667 10 14.1667C5.41667 14.1667 2.5 9.16667 2.5 9.16667C2.5 9.16667 5.41667 4.16667 10 4.16667C14.5833 4.16667 17.5 9.16667 17.5 9.16667Z" />
    </svg>
  );
}

export function BackArrowIcon({ className = "w-4 h-4", size = 16 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className={className}>
      <path d="M11.6667 14.1667L7.5 10L11.6667 5.83333" />
    </svg>
  );
}

export function NotifyIcon({ className = "w-5 h-5", size = 20 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className={className}>
      <path d="M15.8333 17.5V15.8333C15.8333 14.9493 15.4821 14.1014 14.857 13.4763C14.2319 12.8512 13.3841 12.5 12.5 12.5H7.50001C6.61596 12.5 5.76811 12.8512 5.143 13.4763C4.51787 14.1014 4.16668 14.9493 4.16668 15.8333V17.5" />
      <path d="M10 9.16667C11.841 9.16667 13.3333 7.67428 13.3333 5.83333C13.3333 3.99238 11.841 2.5 10 2.5C8.15906 2.5 6.66667 3.99238 6.66667 5.83333C6.66667 7.67428 8.15906 9.16667 10 9.16667Z" />
    </svg>
  );
}

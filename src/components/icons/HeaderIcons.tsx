import React from "react";

interface IconProps {
  className?: string;
  size?: number;
}

export function NotificationIcon({ className = "w-5 h-5", size = 20 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" className={className}>
      <path d="M12.9238 18.3333C12.5904 18.8958 11.9754 19.3083 11.2338 19.4675C10.7413 19.5733 10.2338 19.5733 9.74043 19.4675C8.99876 19.3083 8.38376 18.8958 8.05043 18.3333M7.50043 7.08333C7.50043 5.42459 8.84168 4.08333 10.5004 4.08333C12.1592 4.08333 13.5004 5.42459 13.5004 7.08333C13.5004 11.0833 15.1671 12.0833 15.1671 14.5833C15.1671 14.7739 15.1166 14.9612 15.0205 15.1264C14.9244 15.2917 14.7858 15.4292 14.6186 15.5252C14.4513 15.6212 14.2612 15.6724 14.0671 15.6741C13.873 15.6758 13.6817 15.628 13.5121 15.5358C11.693 14.5367 9.2796 14.5367 7.46043 15.5358C7.29088 15.628 7.09951 15.6758 6.90543 15.6741C6.71134 15.6724 6.52119 15.6212 6.35398 15.5252C6.18676 15.4292 6.04812 15.2917 5.95204 15.1264C5.85596 14.9612 5.80552 14.7739 5.80543 14.5833C5.80543 12.0833 7.50043 11.0833 7.50043 7.08333Z" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
      <path d="M14.6667 6.05917C15.4192 6.84083 15.8333 7.91583 15.8333 9.16667M5.16667 6.05917C4.41417 6.84083 4 7.91583 4 9.16667" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
      <circle cx="15.8334" cy="5" r="2.5" fill="#A5CC25" fillOpacity="0.14" stroke="#A5CC25"/>
      <circle cx="15.8334" cy="5" r="1.66667" fill="#A5CC25"/>
    </svg>
  );
}

export function SidebarToggleIcon({ className = "w-9 h-9", size = 36 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg" className={className}>
      <rect x="0.35" y="0.35" width="35.3" height="35.3" rx="7.65" fill="#A5CC25" fillOpacity="0.14"/>
      <path d="M19.4677 18.0003L15.3427 13.8753C15.0277 13.5603 15.0277 13.0653 15.3427 12.7503C15.6577 12.4353 16.1527 12.4353 16.4677 12.7503L21.1427 17.4253C21.4577 17.7403 21.4577 18.2503 21.1427 18.5653L16.4677 23.2403C16.1527 23.5553 15.6577 23.5553 15.3427 23.2403C15.0277 22.9253 15.0277 22.4303 15.3427 22.1153L19.4677 18.0003Z" fill="#A5CC25"/>
      <rect x="0.35" y="0.35" width="35.3" height="35.3" rx="7.65" stroke="#A5CC25" strokeWidth="0.7"/>
    </svg>
  );
}

export function SearchIcon({ className = "w-5 h-5", size = 20 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className}>
      <circle cx="11" cy="11" r="8" />
      <line x1="21" y1="21" x2="16.65" y2="16.65" />
    </svg>
  );
}

export function MenuIcon({ className = "w-6 h-6", size = 24 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className}>
      <rect x="3" y="3" width="18" height="18" rx="2" />
      <path d="M9 3v18" />
    </svg>
  );
}

export function CloseIcon({ className = "w-6 h-6", size = 24 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className}>
      <line x1="18" y1="6" x2="6" y2="18" />
      <line x1="6" y1="6" x2="18" y2="18" />
    </svg>
  );
}

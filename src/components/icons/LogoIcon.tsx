import React from "react";
import Image from "next/image";

export default function LogoIcon({ 
  className = "w-40 h-auto", 
  isCollapsed = false 
}: { 
  className?: string,
  isCollapsed?: boolean
}) {
  if (isCollapsed) {
    return (
      <div className="flex flex-col items-center justify-center w-10 h-10">
        <Image 
          src="/logo/meta-logo.png" 
          alt="Marine Social Navigation Logo" 
          width={40} 
          height={40} 
          className="object-contain"
          priority
        />
      </div>
    );
  }

  return (
    <div className={`flex flex-col items-center justify-center ${className}`}>
      <Image 
        src="/logo/logo.svg" 
        alt="Reel Circle Logo" 
        width={160} 
        height={48} 
        className="object-contain w-full h-full"
        priority
      />
    </div>
  );
}

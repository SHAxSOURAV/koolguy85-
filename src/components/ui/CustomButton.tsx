import { ButtonHTMLAttributes, ReactNode } from "react";

export interface CustomButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "gradient" | "secondary" | "outline" | "ghost";
  size?: "sm" | "md" | "lg";
  icon?: ReactNode;
  children?: ReactNode;
  fullWidth?: boolean;
}

export function CustomButton({
  variant = "gradient",
  size = "md",
  icon,
  children,
  fullWidth = false,
  className = "",
  type = "button",
  ...props
}: CustomButtonProps) {
  const baseStyles =
    "inline-flex items-center justify-center gap-2 font-bold tracking-wide transition-all duration-200 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed select-none rounded-[10px]";

  const sizeStyles = {
    sm: "h-9 px-3.5 text-xs",
    md: "h-12 px-6 text-sm",
    lg: "h-14 px-8 text-base",
  };

  const variantStyles = {
    gradient:
      "bg-gradient-g1 text-white shadow-md hover:-translate-y-0.5 hover:shadow-lg hover:brightness-110 active:translate-y-0 active:shadow-md border-0",
    secondary:
      "bg-[#012642]/85 text-white border border-[#325e7b] hover:border-accent hover:bg-[#083b5e] hover:-translate-y-0.5 active:translate-y-0",
    outline:
      "bg-transparent text-white border border-white/30 hover:border-accent hover:text-accent hover:-translate-y-0.5 active:translate-y-0",
    ghost:
      "bg-transparent text-white hover:bg-white/10 hover:-translate-y-0.5 active:translate-y-0",
  };

  return (
    <button
      type={type}
      className={`${baseStyles} ${sizeStyles[size]} ${variantStyles[variant]} ${fullWidth ? "w-full" : ""} ${className}`}
      {...props}
    >
      {icon && <span className="flex items-center justify-center shrink-0">{icon}</span>}
      {children && <span>{children}</span>}
    </button>
  );
}

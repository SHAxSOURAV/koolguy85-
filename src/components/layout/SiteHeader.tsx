"use client";

import { Drawer } from "antd";
import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { BrandLogo } from "@/components/ui/BrandLogo";
import { CustomButton } from "@/components/ui/CustomButton";

const links = [
  { label: "Home", href: "/" },
  { label: "About", href: "/about" },
  { label: "Contact", href: "/contact" },
];

export function SiteHeader() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const active = (href: string) => (href === "/" ? pathname === "/" : pathname.startsWith(href));

  return (
    <header className="relative z-50 h-[120px] border-b border-white/20 bg-primary text-theme max-[1100px]:h-[92px] max-[600px]:h-[76px]">
      <div className="container mx-auto grid h-full grid-cols-[1fr_auto_1fr] items-center gap-x-12 px-6 max-[1100px]:grid-cols-[1fr_auto] max-[600px]:px-3.5">
        <BrandLogo />
        <nav className="flex items-center gap-14 max-[1100px]:hidden" aria-label="Main navigation">
          {links.map((link) => (
            <Link
              className={`relative rounded-xl px-6 py-3.5 text-base font-medium transition-colors hover:bg-[#17433f]/55 ${active(link.href) ? "bg-[#17433f]/80 after:absolute after:bottom-0 after:left-1/2 after:h-[3px] after:w-5 after:-translate-x-1/2 after:rounded-sm after:bg-accent" : ""}`}
              href={link.href}
              key={link.label}
            >
              {link.label}
            </Link>
          ))}
        </nav>
        <div className="justify-self-end max-[1100px]:hidden">
          <CustomButton
            variant="gradient"
            icon={<Image src="/icon/calendar.svg" alt="" width={18} height={18} />}
          >
            Coming Soon
          </CustomButton>
        </div>
        <button
          className="hidden justify-self-end text-white max-[1100px]:inline-flex items-center justify-center p-2 rounded-lg hover:bg-white/10"
          aria-label="Open menu"
          onClick={() => setOpen(true)}
        >
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="4" x2="20" y1="12" y2="12"/><line x1="4" x2="20" y1="6" y2="6"/><line x1="4" x2="20" y1="18" y2="18"/></svg>
        </button>
      </div>
      <Drawer
        open={open}
        onClose={() => setOpen(false)}
        closeIcon={<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>}
        styles={{
          body: { background: "var(--color-primary)" },
          header: { background: "var(--color-primary)", borderColor: "rgba(255,255,255,0.1)" },
        }}
      >
        <nav className="flex flex-col gap-2.5 text-lg text-white">
          {links.map((link) => (
            <Link
              className="rounded-[9px] px-3.5 py-[13px] hover:bg-primary-light"
              href={link.href}
              key={link.label}
              onClick={() => setOpen(false)}
            >
              {link.label}
            </Link>
          ))}
          <div className="mt-4">
            <CustomButton
              variant="gradient"
              fullWidth
              icon={<Image src="/icon/calendar.svg" alt="" width={18} height={18} />}
            >
              Coming Soon
            </CustomButton>
          </div>
        </nav>
      </Drawer>
    </header>
  );
}



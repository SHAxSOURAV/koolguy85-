import Image from "next/image";
import Link from "next/link";
import { BrandLogo } from "@/components/ui/BrandLogo";

export function SiteFooter() {
  return (
    <footer className="flex min-h-[146px] items-center bg-footer text-theme-muted">
      <div className="container mx-auto grid grid-cols-[1.2fr_.8fr_1.2fr_1fr] items-center gap-8 px-6 max-[1100px]:grid-cols-2 max-[1100px]:py-9 max-[600px]:grid-cols-1 max-[600px]:justify-items-center max-[600px]:px-3.5 max-[600px]:text-center">
        <BrandLogo />
        <div className="flex gap-3.5" aria-label="Social links">
          <a
            className="grid size-[39px] place-items-center rounded-[10px] bg-[#243208]"
            href="https://www.facebook.com/ReelCircleFishingFL"
            aria-label="Facebook"
          >
            <Image src="/icon/facebook.svg" alt="Facebook" width={18} height={18} />
          </a>
          <a
            className="grid size-[39px] place-items-center rounded-[10px] bg-[#243208]"
            href="https://www.instagram.com/reelcirclefishing/"
            aria-label="Instagram"
          >
            <Image src="/icon/instagram.svg" alt="Instagram" width={18} height={18} />
          </a>
          <a
            className="grid size-[39px] place-items-center rounded-[10px] bg-[#243208]"
            href="https://www.youtube.com/@ReelCircleFishing/shorts"
            aria-label="YouTube"
          >
            <Image src="/icon/youtube.svg" alt="YouTube" width={18} height={18} />
          </a>
        </div>
        <div className="flex items-center gap-[18px] text-[13px] max-[600px]:order-4">
          <Link href="/privacy-policy" className="hover:text-white transition-colors">Privacy Policy</Link>
          <span className="h-[25px] w-px bg-[#777]" />
          <Link href="/terms" className="hover:text-white transition-colors">Terms &amp; Conditions</Link>
        </div>
        <p className="text-xs text-white text-end">
          <em>
            <span className="text-accent">©</span> 2026 ReelCircle Fishing LLC. All
            <br className="max-[600px]:hidden" /> rights reserved.
          </em>
        </p>
      </div>
    </footer>
  );
}

import Image from "next/image";
import Link from "next/link";

export function BrandLogo() {
  return (
    <Link
      href="/"
      className="inline-flex w-[262px] max-w-full max-[1100px]:w-[230px] max-[600px]:w-[190px]"
      aria-label="Marine Social Navigation home"
    >
      <Image
        src="/images/logo/logo.svg"
        alt="Marine Social Navigation"
        width={262}
        height={48}
        priority
        className="block h-auto w-full"
      />
    </Link>
  );
}

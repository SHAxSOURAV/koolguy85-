import type { Metadata } from "next";
import { AntdRegistry } from "@ant-design/nextjs-registry";
import { Nunito_Sans } from "next/font/google";
import { AosProvider } from "@/components/providers/AosProvider";
import { SiteFooter } from "@/components/layout/SiteFooter";
import { SiteHeader } from "@/components/layout/SiteHeader";
import "./globals.css";

const nunitoSans = Nunito_Sans({
  subsets: ["latin"],
  weight: ["400", "600", "700", "800", "900"],
  variable: "--font-main",
});

export const metadata: Metadata = {
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL || "https://example.com" || "https://example.com"),
  title: {
    default: "Marine Social Navigation | Connect. Fish. Explore.",
    template: "%s | Marine Social Navigation",
  },
  description:
    "The social fishing app for anglers — connect with local fishing buddies, view live maps, identify catches with Fish ID, and plan your next fishing trip.",
  keywords: [
    "Marine Social Navigation",
    "Fishing App",
    "Anglers Community",
    "Fish ID",
    "Buddy Up",
    "Live Fishing Map",
    "Fishing Spots",
  ],
  authors: [{ name: "Marine Social Navigation" }],
  icons: {
    icon: "/meta-logo.png",
    shortcut: "/meta-logo.png",
    apple: "/meta-logo.png",
  },
  openGraph: {
    title: "Marine Social Navigation | Connect. Fish. Explore.",
    description:
      "The social fishing app for anglers — connect with local fishing buddies, view live maps, identify catches with Fish ID, and plan your next fishing trip.",
    siteName: "Marine Social Navigation",
    images: [
      {
        url: "/meta-logo.png",
        width: 1200,
        height: 630,
        alt: "Marine Social Navigation App Logo",
      },
    ],
    locale: "en_US",
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title: "Marine Social Navigation | Connect. Fish. Explore.",
    description:
      "The social fishing app for anglers — connect with local fishing buddies, view live maps, identify catches with Fish ID, and plan your next fishing trip.",
    images: ["/meta-logo.png"],
  },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={nunitoSans.variable}>
      <body className="m-0 bg-white font-sans text-[#0e2433]">
        <AntdRegistry>
          <AosProvider>
            <SiteHeader />
            <main>{children}</main>
            <SiteFooter />
          </AosProvider>
        </AntdRegistry>
      </body>
    </html>
  );
}

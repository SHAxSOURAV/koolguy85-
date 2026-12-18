import type { Metadata } from "next";
import AntdProvider from "@/providers/AntdProvider";
import ReduxProvider from "@/providers/ReduxProvider";
import "antd/dist/reset.css";
// @ts-ignore: side-effect import for global CSS
import "./globals.css";

export const metadata: Metadata = {
  title: "Marine Social Navigation Admin",
  description: "Modern Admin Dashboard built with Next.js, TypeScript, Ant Design, and Tailwind CSS",
  icons: {
    icon: [{ url: "/favicon.ico?v=2", type: "image/x-icon" }],
    shortcut: "/favicon.ico?v=2",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="bg-dark-main text-white font-sans antialiased min-h-screen">
        <ReduxProvider>
          <AntdProvider>{children}</AntdProvider>
        </ReduxProvider>
      </body>
    </html>
  );
}

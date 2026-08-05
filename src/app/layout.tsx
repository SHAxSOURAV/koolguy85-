import type { Metadata } from "next";
import AntdProvider from "@/providers/AntdProvider";
import "./globals.css";

export const metadata: Metadata = {
  title: "Koolguy85 Admin Dashboard",
  description: "Modern Admin Dashboard built with Next.js, TypeScript, Ant Design, and Tailwind CSS",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="bg-dark-main text-white font-sans antialiased min-h-screen">
        <AntdProvider>{children}</AntdProvider>
      </body>
    </html>
  );
}

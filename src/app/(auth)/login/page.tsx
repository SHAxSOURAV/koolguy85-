"use client";

import React, { Suspense } from "react";
import LoginForm from "@/components/auth/LoginForm";

export default function LoginPage() {
  return (
    <main className="min-h-screen w-full bg-[#020d18] flex items-center justify-center p-4 relative overflow-hidden">
      <div className="absolute top-8 left-8">
        <h1 className="text-xl font-bold text-slate-500"></h1>
      </div>
      <Suspense fallback={null}>
        <LoginForm />
      </Suspense>
    </main>
  );
}

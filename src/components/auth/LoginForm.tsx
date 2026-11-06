"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { App } from "antd";
import LogoIcon from "@/components/icons/LogoIcon";
import { useSigninMutation } from "@/redux/features/auth/authApi";
import { logout } from "@/redux/features/auth/authSlice";
import { useAppDispatch } from "@/redux/hooks";
import { getApiErrorMessage } from "@/utils/apiError";
import { clearAuth, decodeJwtRole, isAdminRole } from "@/utils/authStorage";

export default function LoginForm() {
  const { message } = App.useApp();
  const dispatch = useAppDispatch();
  const searchParams = useSearchParams();
  const [showPassword, setShowPassword] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);

  const [signin, { isLoading }] = useSigninMutation();

  useEffect(() => {
    if (searchParams.get("error") === "unauthorized") {
      setError("Access denied: Only administrators can access this dashboard.");
    }
  }, [searchParams]);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!email.trim() || !password) {
      setError("Please enter both your email and password.");
      return;
    }

    try {
      const res = await signin({ email: email.trim(), password }).unwrap();
      const role = res.user?.role || decodeJwtRole(res.access_token);

      if (!isAdminRole(role)) {
        dispatch(logout());
        clearAuth();
        setError("Access denied: Only administrators can access this dashboard.");
        return;
      }

      message.success("Logged in successfully.");
      // Hard navigation: the middleware must see the just-written cookie.
      window.location.replace("/");
    } catch (err) {
      setError(getApiErrorMessage(err, "Invalid email or password."));
    }
  };

  return (
    <div className="w-full max-w-[720px] bg-[#020d18] border border-[#0a3452] rounded-3xl p-8 shadow-2xl z-10">
      <div className="flex justify-center mb-6">
        <LogoIcon />
      </div>
      
      <div className="text-center mb-8">
        <h2 className="text-xl font-bold text-white mb-2">Login to Account</h2>
        <p className="text-xs text-slate-400">Please enter your email and password to continue</p>
      </div>

      <form className="space-y-5" onSubmit={handleLogin}>
        <div>
          <label className="block text-xs font-semibold text-slate-300 mb-2">Email Address</label>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
            placeholder="Enter your email address"
            className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white placeholder-slate-500 focus:border-primary-lime outline-none text-sm"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-300 mb-2">Password</label>
          <div className="relative">
            <input
              type={showPassword ? "text" : "password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              placeholder="••••••••"
              className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white placeholder-slate-500 focus:border-primary-lime outline-none text-sm pr-12"
            />
            <button 
              type="button" 
              onClick={() => setShowPassword(!showPassword)}
              className="absolute right-4 top-3 text-slate-400 hover:text-white z-10 cursor-pointer p-1"
            >
              {showPassword ? (
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>
                  <circle cx="12" cy="12" r="3"></circle>
                </svg>
              ) : (
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path>
                  <line x1="1" y1="1" x2="23" y2="23"></line>
                </svg>
              )}
            </button>
          </div>
        </div>

        {error && (
          <p className="text-xs text-red-400 bg-red-500/10 border border-red-500/30 rounded-lg px-3 py-2">
            {error}
          </p>
        )}

        <div className="flex items-center justify-between text-xs pt-1">
          <label className="flex items-center gap-2 cursor-pointer">
            <input type="checkbox" className="w-4 h-4 rounded border-[#0a3452] bg-[#021424] checked:bg-primary-lime cursor-pointer appearance-none checked:bg-[url('data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxNCIgaGVpZ2h0PSIxNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiMwMjBkMTgiIHN0cm9rZS13aWR0aD0iMyIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48cG9seWxpbmUgcG9pbnRzPSIyMCA2IDkgMTcgNCAxMiI+PC9wb2x5bGluZT48L3N2Zz4=')] bg-center bg-no-repeat" />
            <span className="text-slate-300 font-medium">Remember me</span>
          </label>
          <Link href="/forgot-password" className="text-[#7ac925] hover:text-[#0ea5e9] font-medium transition-colors">
            Forgot password?
          </Link>
        </div>

        <button
          type="submit"
          disabled={isLoading}
          className="w-full py-3.5 px-4 bg-gradient-to-r from-[#74bf22] to-[#009ce3] text-[#020d18] font-bold rounded-xl hover:opacity-90 transition-opacity mt-6 text-sm disabled:opacity-60 disabled:cursor-not-allowed"
        >
          {isLoading ? "Logging in..." : "Log In"}
        </button>
      </form>
    </div>
  );
}

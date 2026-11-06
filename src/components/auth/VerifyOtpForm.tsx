"use client";

import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { App } from "antd";
import { useForgotPasswordMutation } from "@/redux/features/auth/authApi";
import { setResetOtp } from "@/redux/features/auth/authSlice";
import { useAppDispatch, useAppSelector } from "@/redux/hooks";
import { getApiErrorMessage } from "@/utils/apiError";

const RESEND_SECONDS = 30;

export default function VerifyOtpForm() {
  const router = useRouter();
  const dispatch = useAppDispatch();
  const { message } = App.useApp();
  const { resetEmail, hydrated } = useAppSelector((state) => state.auth);

  const [otp, setOtp] = useState(["", "", "", "", "", ""]);
  const [error, setError] = useState<string | null>(null);
  const [secondsLeft, setSecondsLeft] = useState(RESEND_SECONDS);
  const inputRefs = useRef<(HTMLInputElement | null)[]>([]);

  const [forgotPassword, { isLoading: isResending }] = useForgotPasswordMutation();

  // The OTP is issued for a specific email — without it there is nothing to verify.
  useEffect(() => {
    if (hydrated && !resetEmail) {
      router.replace("/forgot-password");
    }
  }, [hydrated, resetEmail, router]);

  useEffect(() => {
    if (secondsLeft <= 0) return;
    const timer = setInterval(() => setSecondsLeft((s) => (s > 0 ? s - 1 : 0)), 1000);
    return () => clearInterval(timer);
  }, [secondsLeft]);

  const handleChange = (index: number, value: string) => {
    // Only allow numbers
    if (!/^\d*$/.test(value)) return;

    if (value.length > 1) {
      // Handle paste in a single input (if not caught by onPaste)
      const pastedData = value.slice(0, 6).split("");
      const newOtp = [...otp];
      pastedData.forEach((char, i) => {
        if (index + i < 6) newOtp[index + i] = char;
      });
      setOtp(newOtp);
      
      // Focus next available input
      const nextIndex = Math.min(index + pastedData.length, 5);
      inputRefs.current[nextIndex]?.focus();
      return;
    }

    const newOtp = [...otp];
    newOtp[index] = value;
    setOtp(newOtp);

    // Auto focus next input
    if (value !== "" && index < 5) {
      inputRefs.current[index + 1]?.focus();
    }
  };

  const handleKeyDown = (index: number, e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Backspace" && otp[index] === "" && index > 0) {
      // Focus previous input on backspace if current is empty
      inputRefs.current[index - 1]?.focus();
    }
  };

  const handlePaste = (e: React.ClipboardEvent<HTMLInputElement>) => {
    e.preventDefault();
    const pastedData = e.clipboardData.getData("text").replace(/\D/g, "").slice(0, 6).split("");
    if (pastedData.length > 0) {
      const newOtp = [...otp];
      pastedData.forEach((char, i) => {
        if (i < 6) newOtp[i] = char;
      });
      setOtp(newOtp);
      inputRefs.current[Math.min(pastedData.length - 1, 5)]?.focus();
    }
  };

  const handleVerify = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const code = otp.join("");
    if (code.length !== 6) {
      setError("Please enter the full 6-digit verification code.");
      return;
    }

    // The API validates the OTP together with the new password on
    // /auth/reset-password, so we carry the code over to the next step.
    dispatch(setResetOtp(code));
    router.push("/reset-password");
  };

  const handleResend = async () => {
    if (!resetEmail || secondsLeft > 0) return;
    setError(null);
    try {
      const res = await forgotPassword({ email: resetEmail }).unwrap();
      setOtp(["", "", "", "", "", ""]);
      inputRefs.current[0]?.focus();
      setSecondsLeft(RESEND_SECONDS);
      message.success(res?.message || "A new verification code has been sent.");
    } catch (err) {
      setError(getApiErrorMessage(err, "Could not resend the verification code."));
    }
  };

  const formattedCountdown = `00:${String(secondsLeft).padStart(2, "0")}`;

  return (
    <div className="w-full max-w-[720px] bg-[#020d18] border border-[#0a3452] rounded-3xl p-8 shadow-2xl z-10">
      <div className="mb-8">
        <h2 className="text-xl font-bold text-white mb-2">Verify Your OTP</h2>
        <p className="text-xs text-slate-400 leading-relaxed">
          Enter the 6-digit verification code sent to{" "}
          <span className="text-slate-200 font-semibold">{resetEmail || "your email address"}</span>.
        </p>
      </div>

      <form className="space-y-6" onSubmit={handleVerify}>
        <div>
          <label className="block text-xs font-semibold text-slate-300 mb-3">Verification Code</label>
          <div className="flex items-center justify-between gap-3">
            {otp.map((digit, index) => (
              <input
                key={index}
                ref={(el) => { inputRefs.current[index] = el; }}
                type="text"
                inputMode="numeric"
                maxLength={1}
                placeholder="•"
                value={digit}
                onChange={(e) => handleChange(index, e.target.value)}
                onKeyDown={(e) => handleKeyDown(index, e)}
                onPaste={handlePaste}
                className="w-full h-14 text-center text-2xl placeholder-slate-400 rounded-xl bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none transition-colors"
              />
            ))}
          </div>
        </div>

        {error && (
          <p className="text-xs text-red-400 bg-red-500/10 border border-red-500/30 rounded-lg px-3 py-2">
            {error}
          </p>
        )}

        <div className="flex items-center justify-between text-xs font-medium">
          <span className="text-slate-400">Didn&apos;t receive the code?</span>
          {secondsLeft > 0 ? (
            <span className="text-[#7ac925]">Resend in {formattedCountdown}</span>
          ) : (
            <button
              type="button"
              onClick={handleResend}
              disabled={isResending}
              className="text-[#7ac925] hover:text-[#0ea5e9] font-semibold transition-colors disabled:opacity-60"
            >
              {isResending ? "Sending..." : "Resend code"}
            </button>
          )}
        </div>

        <button
          type="submit"
          className="w-full mt-2 py-3.5 px-4 bg-gradient-to-r from-[#74bf22] to-[#009ce3] text-[#020d18] font-bold rounded-xl hover:opacity-90 transition-opacity text-sm"
        >
          Verify Code
        </button>
      </form>
    </div>
  );
}

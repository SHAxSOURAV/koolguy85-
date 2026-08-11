"use client";

import React, { useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { useParams, useRouter } from "next/navigation";
import UserAvatar from "@/components/common/UserAvatar";
import CustomButton from "@/components/common/CustomButton";
import { WarningToaster } from "@/components/toaster";
import { REPORTED_POSTS, ReportStatus } from "@/constants/reportedPosts";

export default function ReportDetailsPage() {
  const router = useRouter();
  const params = useParams<{ id: string }>();
  const report = REPORTED_POSTS.find((item) => item.id === params.id) ?? REPORTED_POSTS[0];
  const [status, setStatus] = useState<ReportStatus>(report.status);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const nextStatus: ReportStatus = status === "Pending" ? "Resolved" : "Pending";

  const confirmStatusChange = () => {
    setStatus(nextStatus);
    setConfirmOpen(false);
  };

  return (
    <div className="space-y-5">
      <button onClick={() => router.back()} className="flex items-center gap-2 text-xl font-bold text-white hover:text-primary-lime">
        <Image src="/back-array.svg" alt="Back" width={30} height={30} /> Report Details
      </button>

      <Section title="Report Information">
        <div className="grid grid-cols-1 gap-5 text-xs md:grid-cols-2">
          <Info label="Reported On" value="27 Aug 2026 - 06:20 AM" />
          <div><span className="mb-1 block text-slate-400">Report Status</span><ReportBadge status={status} /></div>
          <Info label="Report Type" value={report.reportType} />
          <div className="md:col-span-2"><Info label="Brief Description" value="This post contains content that may violate the community guidelines." /></div>
        </div>
      </Section>

      <Section title="Reported By">
        <div className="grid grid-cols-[minmax(180px,1.2fr)_minmax(180px,1fr)_120px_90px_80px] items-center gap-4 text-xs">
          <div className="flex items-center gap-3"><UserAvatar name="Emily Carter" size="sm" /><span>Emily Carter</span></div>
          <span className="text-slate-300">saifuddin.ui@gmail.com</span><span className="text-slate-300">Jul 12, 2025</span>
          <span className="rounded-full bg-[#07472c] px-3 py-1 text-center text-[#2ce67a]">Active</span>
          <Link href="/users/u-1" className="mx-auto flex h-8 w-8 items-center justify-center rounded-lg bg-[#193b26] text-primary-lime"><UserIcon /></Link>
        </div>
      </Section>

      <Section title="Reported Post">
        <div className="grid grid-cols-[140px_minmax(300px,1fr)_80px_80px_130px_60px] items-center gap-4 text-xs">
          <div className="flex items-center gap-3"><UserAvatar name="Sophia Bennett" size="sm" /><span>Sophia Bennett</span></div>
          <div className="flex items-center gap-3"><img src={report.image} alt="Post" className="h-12 w-16 rounded-lg object-cover"/><span className="line-clamp-2 text-slate-200">{report.caption}</span></div>
          <span>124</span><span>18</span><span>15 Aug 2026</span>
          <Link href={`/posts/${report.postId}`} title="View community post" className="table-eye-action flex h-9 w-9 items-center justify-center text-primary-lime"><Image src="/eye.svg" alt="View community post" width={17} height={17} /></Link>
        </div>
      </Section>

      <CustomButton title={`Mark as ${nextStatus}`} function={() => setConfirmOpen(true)} variant="primary" icon={<StatusIcon />} className={`!px-6 !py-3 !rounded-xl ${nextStatus === "Pending" ? "!bg-none !bg-[#ff9f0a]" : ""}`} />

      <WarningToaster isOpen={confirmOpen} onClose={() => setConfirmOpen(false)} onConfirm={confirmStatusChange}
        title={`Mark Report as ${nextStatus}?`}
        message={nextStatus === "Resolved" ? "Are you sure you want to mark this report as resolved? The report will be considered reviewed and completed." : "Are you sure you want to move this report back to pending? It will remain open for further review."}
      />
    </div>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return <section className="overflow-x-auto rounded-2xl border border-dark-borderLight bg-dark-card"><h2 className="border-b border-dark-border px-5 py-4 text-sm font-bold italic text-white">{title}</h2><div className="min-w-[700px] p-5">{children}</div></section>;
}
function Info({ label, value }: { label: string; value: string }) { return <div><span className="mb-1 block text-slate-400">{label}</span><span className="font-semibold text-white">{value}</span></div>; }
function ReportBadge({ status }: { status: ReportStatus }) { return <span className={`inline-flex rounded-full px-3 py-1 text-[11px] ${status === "Resolved" ? "bg-[#07472c] text-[#2ce67a]" : "bg-[#59420a] text-[#f4b719]"}`}>{status}</span>; }
function UserIcon() { return <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="8" r="4"/><path d="M5 21a7 7 0 0 1 14 0"/></svg>; }
function StatusIcon() { return <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="m5 12 4 4L19 6"/></svg>; }

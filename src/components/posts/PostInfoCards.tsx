import React from "react";
import { formatDateTime } from "@/utils/datetime";

interface PostInfoCardsProps {
  authorName?: string;
  authorUsername?: string;
  createdAt?: string;
  caption?: string | null;
}

export default function PostInfoCards({
  authorName,
  authorUsername,
  createdAt,
  caption,
}: PostInfoCardsProps) {
  const displayAuthor = authorUsername
    ? authorUsername.startsWith("@")
      ? authorUsername
      : `@${authorUsername}`
    : authorName || "—";

  return (
    <div className="space-y-6">
      <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
        <div className="bg-[#021424] px-5 py-3 border-b border-dark-border/60">
          <h3 className="text-sm font-bold text-white">Post Information</h3>
        </div>
        <div className="p-5 grid grid-cols-2 gap-4 text-xs">
          <div>
            <span className="text-slate-400 block mb-1">Posted By</span>
            <span className="font-semibold text-white">{displayAuthor}</span>
          </div>
          <div>
            <span className="text-slate-400 block mb-1">Posted On</span>
            <span className="font-semibold text-slate-200">{formatDateTime(createdAt)}</span>
          </div>
        </div>
      </div>

      <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
        <div className="bg-[#021424] px-5 py-3 border-b border-dark-border/60">
          <h3 className="text-sm font-bold text-white">Caption</h3>
        </div>
        <div className="p-5 text-xs text-slate-300 leading-relaxed whitespace-pre-line">
          {caption || "No caption provided for this post."}
        </div>
      </div>
    </div>
  );
}

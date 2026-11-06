import React from "react";

interface PostEngagementCardsProps {
  city?: string | null;
  likesCount?: number;
  commentsCount?: number;
  viewsCount?: number;
  sharesCount?: number;
  reactions?: Record<string, number | undefined>;
}

export default function PostEngagementCards({
  city,
  likesCount = 0,
  commentsCount = 0,
  viewsCount = 0,
  sharesCount = 0,
  reactions,
}: PostEngagementCardsProps) {
  // If reactions bag is available, sum or show total reactions
  const totalReactions =
    reactions && Object.keys(reactions).length > 0
      ? Object.values(reactions).reduce<number>((acc, v) => acc + (v || 0), 0)
      : likesCount;

  return (
    <div className="space-y-6">
      <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-5 shadow-none">
        <h3 className="text-sm font-bold text-white mb-4 pb-3 border-b border-dark-border/60">
          Location
        </h3>
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#082e4a] border border-[#0d456f] flex items-center justify-center shrink-0 text-primary-lime">
            <svg
              width="20"
              height="20"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0z" />
              <circle cx="12" cy="10" r="3" />
            </svg>
          </div>
          <div>
            <span className="text-[11px] text-slate-400 block">City / State</span>
            <span className="text-xs font-semibold text-white">
              {city || "Not specified"}
            </span>
          </div>
        </div>
      </div>

      <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-5 shadow-none">
        <h3 className="text-sm font-bold text-white mb-4 pb-3 border-b border-dark-border/60">
          Engagement
        </h3>
        <div className="space-y-3 text-xs">
          <div className="flex items-center justify-between p-2.5 rounded-xl bg-dark-main border border-dark-border/40">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-[#3d162a] border border-[#6b1e42] flex items-center justify-center text-[#ff3366]">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                  <path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z" />
                </svg>
              </div>
              <span className="font-semibold text-slate-300">Reactions</span>
            </div>
            <span className="font-extrabold text-white">{totalReactions}</span>
          </div>

          <div className="flex items-center justify-between p-2.5 rounded-xl bg-dark-main border border-dark-border/40">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-[#0d2a45] border border-[#16426b] flex items-center justify-center text-[#009ce3]">
                <svg
                  width="16"
                  height="16"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                >
                  <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
                </svg>
              </div>
              <span className="font-semibold text-slate-300">Comments</span>
            </div>
            <span className="font-extrabold text-white">{commentsCount}</span>
          </div>

          <div className="flex items-center justify-between p-2.5 rounded-xl bg-dark-main border border-dark-border/40">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-[#27163d] border border-[#49226e] flex items-center justify-center text-[#a855f7]">
                <svg
                  width="16"
                  height="16"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                >
                  <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                  <circle cx="12" cy="12" r="3" />
                </svg>
              </div>
              <span className="font-semibold text-slate-300">Views</span>
            </div>
            <span className="font-extrabold text-white">{viewsCount}</span>
          </div>

          {sharesCount > 0 && (
            <div className="flex items-center justify-between p-2.5 rounded-xl bg-dark-main border border-dark-border/40">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg bg-[#143329] border border-[#1f5945] flex items-center justify-center text-[#2ce67a]">
                  <svg
                    width="16"
                    height="16"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                  >
                    <circle cx="18" cy="5" r="3" />
                    <circle cx="6" cy="12" r="3" />
                    <circle cx="18" cy="19" r="3" />
                    <line x1="8.59" y1="13.51" x2="15.42" y2="17.49" />
                    <line x1="15.41" y1="6.51" x2="8.59" y2="10.49" />
                  </svg>
                </div>
                <span className="font-semibold text-slate-300">Shares</span>
              </div>
              <span className="font-extrabold text-white">{sharesCount}</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

"use client";

import React from "react";
import { Select } from "antd";

export type PaginationItem = number | "...";

export function getPaginationItems(current: number, totalPages: number): PaginationItem[] {
  if (totalPages <= 0) return [];
  if (totalPages <= 4) {
    return Array.from({ length: totalPages }, (_, i) => i + 1);
  }

  const pages = new Set<number>();
  pages.add(1);
  if (current - 1 > 1) pages.add(current - 1);
  pages.add(current);
  if (current + 1 < totalPages) pages.add(current + 1);
  pages.add(totalPages);

  const sorted = Array.from(pages).sort((a, b) => a - b);
  const items: PaginationItem[] = [];

  for (let i = 0; i < sorted.length; i++) {
    if (i > 0) {
      const diff = sorted[i] - sorted[i - 1];
      if (diff > 1) {
        items.push("...");
      }
    }
    items.push(sorted[i]);
  }

  return items;
}

interface CustomPaginationProps {
  current: number;
  total: number;
  pageSize: number;
  pageSizeOptions?: number[];
  onPageChange: (page: number) => void;
  onPageSizeChange: (pageSize: number) => void;
  itemLabel?: string;
  className?: string;
}

export default function CustomPagination({
  current,
  total,
  pageSize,
  pageSizeOptions = [10, 20, 50, 100],
  onPageChange,
  onPageSizeChange,
  itemLabel = "users",
  className = "",
}: CustomPaginationProps) {
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  const safeCurrent = Math.min(Math.max(1, current), totalPages);

  const start = total === 0 ? 0 : (safeCurrent - 1) * pageSize + 1;
  const end = Math.min(safeCurrent * pageSize, total);

  const paginationItems = getPaginationItems(safeCurrent, totalPages);

  return (
    <div
      className={`flex flex-col md:flex-row items-center justify-between gap-4 px-5 py-3.5 bg-[#032541] rounded-b-2xl border-t border-dark-border/40 ${className}`}
    >
      {/* Left side: Page size selector and count summary */}
      <div className="flex flex-wrap items-center gap-3 text-xs text-slate-300">
        <div className="flex items-center gap-2">
          <span className="text-slate-400">Rows per page:</span>
          <Select
            value={pageSize}
            onChange={(val) => {
              onPageSizeChange(val);
              onPageChange(1);
            }}
            className="w-24 !h-8 text-xs"
            options={pageSizeOptions.map((opt) => ({
              value: opt,
              label: `${opt}`,
            }))}
          />
        </div>
        <span className="text-slate-500 hidden sm:inline">|</span>
        <span className="text-slate-400">
          {total === 0 ? `0 ${itemLabel}` : `${start}-${end} of ${total} ${itemLabel}`}
        </span>
      </div>

      {/* Right side: Prev Arrow, Numbers + Dots, Next Arrow */}
      <div className="flex items-center gap-1.5">
        {/* Previous Button */}
        <button
          type="button"
          onClick={() => safeCurrent > 1 && onPageChange(safeCurrent - 1)}
          disabled={safeCurrent <= 1}
          aria-label="Previous Page"
          className={`min-w-[38px] h-[38px] px-2.5 rounded-[10px] flex items-center justify-center font-bold transition-all ${
            safeCurrent <= 1
              ? "opacity-35 cursor-not-allowed bg-[#063354] text-white/40 border border-[#1b4b72]"
              : "text-white bg-gradient-to-r from-[#7ac925] to-[#00a0e4] border border-[#36b7ca] shadow-sm hover:brightness-110 active:scale-95 cursor-pointer"
          }`}
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M15 19l-7-7 7-7" />
          </svg>
        </button>

        {/* Page numbers and Dots */}
        {paginationItems.map((item, idx) => {
          if (item === "...") {
            return (
              <span
                key={`dots-${idx}`}
                className="min-w-[32px] h-[38px] flex items-center justify-center text-slate-400 font-bold tracking-wider select-none text-sm"
              >
                ...
              </span>
            );
          }

          const isActive = item === safeCurrent;
          return (
            <button
              key={`page-${item}`}
              type="button"
              onClick={() => onPageChange(item)}
              className={`min-w-[38px] h-[38px] px-3 rounded-[10px] flex items-center justify-center font-semibold text-sm transition-all cursor-pointer ${
                isActive
                  ? "bg-[#032541] border-2 border-[#31516b] text-white shadow-sm"
                  : "bg-transparent text-slate-200 hover:text-white hover:bg-[#063354] border border-transparent"
              }`}
            >
              {item}
            </button>
          );
        })}

        {/* Next Button */}
        <button
          type="button"
          onClick={() => safeCurrent < totalPages && onPageChange(safeCurrent + 1)}
          disabled={safeCurrent >= totalPages}
          aria-label="Next Page"
          className={`min-w-[38px] h-[38px] px-2.5 rounded-[10px] flex items-center justify-center font-bold transition-all ${
            safeCurrent >= totalPages
              ? "opacity-35 cursor-not-allowed bg-[#063354] text-white/40 border border-[#1b4b72]"
              : "text-white bg-gradient-to-r from-[#7ac925] to-[#00a0e4] border border-[#36b7ca] shadow-sm hover:brightness-110 active:scale-95 cursor-pointer"
          }`}
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M9 5l7 7-7 7" />
          </svg>
        </button>
      </div>
    </div>
  );
}

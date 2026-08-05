"use client";

import React from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import PostMediaGallery from "@/components/posts/PostMediaGallery";
import PostInfoCards from "@/components/posts/PostInfoCards";
import PostEngagementCards from "@/components/posts/PostEngagementCards";

export default function PostDetailPage() {
  const router = useRouter();

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3 mb-2">
        <button
          onClick={() => router.back()}
          className="flex items-center gap-2 text-xl font-bold text-white hover:text-primary-lime transition-colors "
        >
          <span className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity">
          <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
        </span>
          <span>Community post</span>
        </button>
      </div>

      <PostMediaGallery />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <PostInfoCards />
        </div>
        <div>
          <PostEngagementCards />
        </div>
      </div>
    </div>
  );
}

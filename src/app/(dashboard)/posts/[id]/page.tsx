"use client";

import React, { useState } from "react";
import Image from "next/image";
import { useParams, useRouter } from "next/navigation";
import PostMediaGallery from "@/components/posts/PostMediaGallery";
import PostInfoCards from "@/components/posts/PostInfoCards";
import PostEngagementCards from "@/components/posts/PostEngagementCards";
import CustomButton from "@/components/common/CustomButton";
import { WarningToaster } from "@/components/toaster";
import { useGetContentDetailQuery } from "@/redux/features/content/contentApi";
import { ErrorState, SkeletonBlock } from "@/components/common/QueryStateView";
import { getApiErrorMessage } from "@/utils/apiError";
import type { PostDetailData } from "@/types/content";

export default function PostDetailPage() {
  const router = useRouter();
  const params = useParams<{ id: string }>();
  const postId = params?.id ?? "";

  const [removeOpen, setRemoveOpen] = useState(false);
  const [isRemoved, setIsRemoved] = useState(false);

  const { data, isLoading, isError, error, refetch } = useGetContentDetailQuery(postId, {
    skip: !postId,
  });

  const handleRemove = () => {
    setIsRemoved(true);
    setRemoveOpen(false);
  };

  const backButton = (
    <div className="flex items-center gap-3 mb-2">
      <button
        onClick={() => router.back()}
        className="flex items-center gap-2 text-xl font-bold text-white hover:text-primary-lime transition-colors"
      >
        <span className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity">
          <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
        </span>
        <span>Community post</span>
      </button>
    </div>
  );

  if (isLoading) {
    return (
      <div className="space-y-6">
        {backButton}
        <SkeletonBlock className="h-72 w-full max-w-xl !rounded-2xl" />
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-6">
            <SkeletonBlock className="h-40 !rounded-2xl" />
            <SkeletonBlock className="h-32 !rounded-2xl" />
          </div>
          <SkeletonBlock className="h-64 !rounded-2xl" />
        </div>
      </div>
    );
  }

  if (isError || !data) {
    return (
      <div className="space-y-6">
        {backButton}
        <ErrorState
          message={getApiErrorMessage(error, "Could not load post details.")}
          onRetry={refetch}
        />
      </div>
    );
  }

  const post: PostDetailData = (data.post_details || data.data) as PostDetailData;

  return (
    <div className="space-y-6">
      {backButton}

      <PostMediaGallery images={post?.images} />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <PostInfoCards
            authorName={post?.author?.full_name}
            authorUsername={post?.author?.username}
            createdAt={post?.created_at}
            caption={post?.title}
          />
          <CustomButton
            title={isRemoved ? "Post Removed" : "Remove Post"}
            function={() => setRemoveOpen(true)}
            variant="danger"
            disabled={isRemoved}
            icon={!isRemoved ? <TrashIcon /> : undefined}
            className={`mt-6 !px-8 !py-3.5 !rounded-xl font-bold ${
              isRemoved
                ? "!bg-[#713435] !border-transparent !text-[#ff6267] !cursor-default !opacity-100"
                : "!bg-[#f83f45] !border-[#f83f45] !text-white"
            }`}
          />
        </div>
        <div>
          <PostEngagementCards
            city={post?.city}
            likesCount={post?.likes_count}
            commentsCount={post?.comments_count}
            viewsCount={post?.views_count}
            sharesCount={post?.shares_count}
            reactions={post?.reaction_counts}
          />
        </div>
      </div>

      <WarningToaster
        isOpen={removeOpen}
        onClose={() => setRemoveOpen(false)}
        onConfirm={handleRemove}
        title="Remove Post?"
        message="Are you sure you want to remove this community post? This action cannot be undone."
        confirmText="Remove Post"
      />
    </div>
  );
}

function TrashIcon() {
  return (
    <svg
      width="18"
      height="18"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M3 6h18" />
      <path d="M8 6V4h8v2" />
      <path d="M19 6l-1 14H6L5 6" />
      <path d="M10 11v5M14 11v5" />
    </svg>
  );
}

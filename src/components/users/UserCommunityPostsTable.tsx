"use client";

import React, { useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { Table, Spin } from "antd";
import type { ColumnsType } from "antd/es/table";
import UserAvatar from "@/components/common/UserAvatar";
import CustomButton from "@/components/common/CustomButton";
import { useGetUserPostsQuery } from "@/redux/features/content/contentApi";
import type { UserPostItem } from "@/types/content";
import { getApiErrorMessage } from "@/utils/apiError";

interface UserCommunityPostsTableProps {
  userId: string;
  userName?: string;
  userAvatar?: string;
}

export default function UserCommunityPostsTable({
  userId,
  userName = "User",
  userAvatar,
}: UserCommunityPostsTableProps) {
  const [page, setPage] = useState(1);
  const pageSize = 10;

  const { data, isLoading, isFetching, isError, error, refetch } = useGetUserPostsQuery(
    { userId, page, size: pageSize },
    { skip: !userId }
  );

  const posts = data?.items ?? [];
  const total = data?.total ?? 0;

  const columns: ColumnsType<UserPostItem> = [
    {
      title: "User",
      key: "user",
      width: 230,
      render: () => (
        <div className="flex items-center gap-3">
          <UserAvatar name={userName} size="md" src={userAvatar} />
          <span className="font-semibold text-white whitespace-nowrap">{userName}</span>
        </div>
      ),
    },
    {
      title: "Post Info",
      key: "postInfo",
      width: 360,
      render: (_, record) => {
        const image =
          record.post_images?.[0] ||
          "https://images.unsplash.com/photo-1544551763-46a013bb70d5?w=200&auto=format&fit=crop";
        const caption = record.title || "Photo update";
        const postId = record.id || record.post_id;

        return (
          <Link
            href={`/posts/${postId}`}
            className="flex items-center gap-3 text-slate-200 hover:text-primary-lime transition-colors text-left group"
          >
            <img
              src={image}
              alt="Post preview"
              className="h-14 w-20 shrink-0 rounded-xl object-cover bg-[#041c2e] border border-dark-border/40 group-hover:border-primary-lime/40 transition-colors"
            />
            <div className="min-w-0">
              <span className="line-clamp-2 max-w-[250px] text-sm leading-snug font-medium">
                {caption}
              </span>
              {record.city && (
                <span className="text-[11px] text-slate-400 block mt-0.5 truncate">
                  📍 {record.city}
                </span>
              )}
            </div>
          </Link>
        );
      },
    },
    {
      title: "Likes",
      dataIndex: "post_reaction_count",
      key: "likes",
      width: 90,
      render: (value) => <span className="text-slate-200 font-semibold">{value ?? 0}</span>,
    },
    {
      title: "Comments",
      dataIndex: "post_comment_count",
      key: "comments",
      width: 110,
      render: (value) => <span className="text-slate-200 font-semibold">{value ?? 0}</span>,
    },
    {
      title: "Posted On",
      key: "postedOn",
      width: 140,
      render: (_, record) => (
        <span className="text-slate-300 whitespace-nowrap text-xs">
          {record.posted_on_formatted || record.posted_on?.slice(0, 10) || "—"}
        </span>
      ),
    },
    {
      title: "Actions",
      key: "actions",
      width: 90,
      align: "start",
      render: (_, record) => {
        const postId = record.id || record.post_id;
        return (
          <CustomButton
            title=""
            href={`/posts/${postId}`}
            variant="secondary"
            icon={
              <Image
                src="/eye.svg"
                alt="View Post"
                width={18}
                height={18}
                className="h-[18px] w-[18px]"
              />
            }
            className="table-eye-action !p-3"
          />
        );
      },
    },
  ];

  if (isError) {
    return (
      <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-8 text-center">
        <p className="text-sm text-red-400 mb-3">
          {getApiErrorMessage(error, "Failed to load community posts.")}
        </p>
        <button
          onClick={() => refetch()}
          className="px-4 py-2 rounded-xl text-xs font-semibold bg-primary-lime text-black hover:opacity-90 transition-opacity"
        >
          Try Again
        </button>
      </div>
    );
  }

  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl shadow-none overflow-x-auto relative">
      <Table
        columns={columns}
        dataSource={posts}
        rowKey={(record) => record.id || record.post_id}
        loading={isLoading || isFetching}
        pagination={{
          current: page,
          pageSize,
          total,
          showSizeChanger: false,
          position: ["bottomCenter"],
          onChange: (newPage) => setPage(newPage),
          hideOnSinglePage: total <= pageSize,
        }}
        locale={{
          emptyText: (
            <div className="py-12 text-center text-slate-400 text-sm">
              No community posts found for this user.
            </div>
          ),
        }}
        className="community-post-table w-full min-w-[900px]"
      />
    </div>
  );
}

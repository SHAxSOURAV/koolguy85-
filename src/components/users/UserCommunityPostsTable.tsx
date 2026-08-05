"use client";

import React from "react";
import Link from "next/link";
import { Table } from "antd";
import type { ColumnsType } from "antd/es/table";
import UserAvatar from "@/components/common/UserAvatar";
import CustomButton from "@/components/common/CustomButton";
import Image from "next/image";

interface PostItem {
  id: string;
  user: string;
  caption: string;
  likes: number;
  comments: number;
  postedOn: string;
}

const mockPosts: PostItem[] = Array(6).fill(null).map((_, i) => ({
  id: `post-${i}`,
  user: "Emily Carter",
  caption: i === 0 ? "Today is an amazing day for fishing! The sun is shining..." : "Amazing morning catch! 🎣",
  likes: 124,
  comments: 18,
  postedOn: "12 Jul 2026",
}));

export default function UserCommunityPostsTable() {
  const columns: ColumnsType<PostItem> = [
    {
      title: "User",
      dataIndex: "user",
      key: "user",
      render: (text) => (
        <div className="flex items-center gap-3">
          <UserAvatar name={text} size="sm" />
          <span className="font-semibold text-white">{text}</span>
        </div>
      ),
    },
    {
      title: "Caption",
      dataIndex: "caption",
      key: "caption",
      align: "center",
      render: (text, record) => (
        <Link href={`/posts/${record.id}`} className="text-slate-300 hover:text-primary-lime text-xs line-clamp-1 transition-colors">
          {text}
        </Link>
      ),
    },
    {
      title: "Likes",
      dataIndex: "likes",
      key: "likes",
      align: "center",
      render: (val) => <span className="text-slate-300 text-xs font-semibold">{val}</span>,
    },
    {
      title: "Comments",
      dataIndex: "comments",
      key: "comments",
      align: "center",
      render: (val) => <span className="text-slate-300 text-xs font-semibold">{val}</span>,
    },
    {
      title: "Posted On",
      dataIndex: "postedOn",
      key: "postedOn",
      align: "center",
      render: (text) => <span className="text-slate-400 text-xs">{text}</span>,
    },
    {
      title: "Actions",
      key: "actions",
      align: "right",
      render: (_, record) => (
        <div className="flex items-center justify-end">
          <CustomButton
            title=""
            href={`/posts/${record.id}`}
            variant="secondary"
            icon={<Image src="/view-doc.svg" alt="View Post" width={16} height={16} className="w-4 h-4" />}
            className="!p-2.5 !rounded-xl"
          />
        </div>
      ),
    },
  ];

  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-5  shadow-none overflow-x-auto">
      <Table
        columns={columns}
        dataSource={mockPosts}
        rowKey="id"
        pagination={{ pageSize: 5 }}
        className="w-full min-w-[700px]"
      />
    </div>
  );
}

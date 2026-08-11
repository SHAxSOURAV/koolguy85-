"use client";

import React from "react";
import Link from "next/link";
import Image from "next/image";
import { Table } from "antd";
import type { ColumnsType } from "antd/es/table";
import UserAvatar from "@/components/common/UserAvatar";
import CustomButton from "@/components/common/CustomButton";

interface PostItem {
  id: string;
  user: string;
  image: string;
  caption: string;
  likes: number;
  comments: number;
  postedOn: string;
}

const names = ["Sophia Bennett", "Liam Johnson", "Ava Thompson", "Noah Williams", "Isabella Davis", "Mason Garcia", "Charlotte Martinez", "Ethan Rodriguez", "Amelia Hernandez"];
const captions = [
  "Today is an ideal day for fishing! With a bright blue sky, a soft breeze...",
  "The weather is just right for fishing! The sun is shining, the wind is calm...",
  "It's an excellent day to go fishing! The sun is out, the air is calm, and...",
  "What a fantastic day for fishing! The skies are clear, the winds are gentle...",
  "Perfect fishing weather awaits! With a clear sky and gentle breeze...",
  "It's a wonderful day to fish! The weather is perfect, the breeze is soft...",
  "Today is a great day for fishing! With clear skies and a gentle breeze...",
  "The conditions are ideal for fishing today! The sun is shining, the breeze...",
  "It's a splendid day for fishing! The sky is bright, the wind is gentle...",
];
const postImages = [
  "https://images.unsplash.com/photo-1544551763-46a013bb70d5?w=200&auto=format&fit=crop",
  "https://images.unsplash.com/photo-1510133768164-a8f7e4d4e3dc?w=200&auto=format&fit=crop",
  "https://images.unsplash.com/photo-1559825481-12a05cc00344?w=200&auto=format&fit=crop",
];
const mockPosts: PostItem[] = names.map((user, i) => ({
  id: `post-${i + 1}`,
  user,
  image: postImages[i % postImages.length],
  caption: captions[i],
  likes: i === 8 ? 145 : 124,
  comments: 18,
  postedOn: "15 Aug 2026",
}));

export default function UserCommunityPostsTable() {
  const columns: ColumnsType<PostItem> = [
    {
      title: "User", dataIndex: "user", key: "user", width: 250,
      render: (text) => <div className="flex items-center gap-3"><UserAvatar name={text} size="md" /><span className="font-semibold text-white whitespace-nowrap">{text}</span></div>,
    },
    {
      title: "Post Info", dataIndex: "caption", key: "caption", width: 360,
      render: (text, record) => (
        <Link href={`/posts/${record.id}`} className="flex items-center gap-3 text-slate-200 hover:text-primary-lime transition-colors text-left">
          <img src={record.image} alt="Post preview" className="h-14 w-20 shrink-0 rounded-xl object-cover" />
          <span className="line-clamp-2 max-w-[250px] text-sm leading-4">{text}</span>
        </Link>
      ),
    },
    { title: "Likes", dataIndex: "likes", key: "likes", width: 100, render: (value) => <span className="text-slate-200">{value}</span> },
    { title: "Comments", dataIndex: "comments", key: "comments", width: 120, render: (value) => <span className="text-slate-200">{value}</span> },
    { title: "Posted On", dataIndex: "postedOn", key: "postedOn", width: 150, render: (value) => <span className="text-slate-200 whitespace-nowrap">{value}</span> },
    {
      title: "Actions", key: "actions", width: 90, align: "center",
      render: (_, record) => (
        <CustomButton title="" href={`/posts/${record.id}`} variant="secondary"
          icon={<Image src="/eye.svg" alt="View Post" width={18} height={18} className="h-[18px] w-[18px]" />}
          className="table-eye-action !p-3" />
      ),
    },
  ];

  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl shadow-none overflow-x-auto">
      <Table columns={columns} dataSource={mockPosts} rowKey="id"
        pagination={{ pageSize: 8, showSizeChanger: false, position: ["bottomCenter"] }}
        className="community-post-table w-full min-w-[900px]" />
    </div>
  );
}

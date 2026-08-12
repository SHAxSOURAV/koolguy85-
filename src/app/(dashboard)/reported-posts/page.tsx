"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { Input, Select, Table } from "antd";
import type { ColumnsType } from "antd/es/table";
import { SearchIcon } from "@/components/icons/HeaderIcons";
import UserAvatar from "@/components/common/UserAvatar";
import { REPORTED_POSTS, ReportedPostItem } from "@/constants/reportedPosts";
import { useRouter } from "next/navigation";

export default function ReportedPostsPage() {
  const [status, setStatus] = useState("all");
  const [search, setSearch] = useState("");
  const router = useRouter();

  const rows = useMemo(() => REPORTED_POSTS.filter((item) => {
    const matchesStatus = status === "all" || item.status === status;
    const query = search.trim().toLowerCase();
    return matchesStatus && (!query || item.reportedBy.toLowerCase().includes(query) || item.caption.toLowerCase().includes(query));
  }), [status, search]);

  const columns: ColumnsType<ReportedPostItem> = [
    {
      title: "Reported Post", key: "post", align: "start", width: 330,
      render: (_, record) => (
        <div className="flex items-center gap-3">
          <img src={record.image} alt="Reported post" className="h-12 w-16 rounded-lg object-cover shrink-0" />
          <span className="max-w-[225px] text-xs leading-4 text-slate-200 line-clamp-2">{record.caption}</span>
        </div>
      ),
    },
    {
      title: "Reported By", dataIndex: "reportedBy", key: "reportedBy", align: "start", width: 210,
      render: (name) => <div className="flex items-center gap-3"><UserAvatar name={name} size="sm" /><span className="text-sm text-white whitespace-nowrap">{name}</span></div>,
    },
    { title: "Report Type", dataIndex: "reportType", key: "reportType", width: 160, render: (value) => <span className="text-xs text-slate-300">{value}</span> },
    { title: "Reported On", dataIndex: "reportedOn", key: "reportedOn", width: 135, render: (value) => <span className="text-xs text-slate-300 whitespace-nowrap">{value}</span> },
    {
      title: "Status", dataIndex: "status", key: "status", width: 110,
      render: (value) => <ReportBadge status={value} />,
    },
    {
      title: "Actions", key: "actions", align: "start", width: 80,
      render: (_, record) => (
        <Link href={`/reported-posts/${record.id}`} title="View report details" className="table-eye-action flex h-9 w-9 items-center justify-center text-primary-lime">
          <Image src="/eye.svg" alt="View Report" width={17} height={17} />
        </Link>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <h1 className="flex items-center gap-2 text-xl font-bold text-white">
          <span onClick={() => router.back()} className="cursor-pointer hover:opacity-80 transition-opacity">
            <Image src="/back-array.svg" alt="" width={30} height={30} />
          </span> Reported Posts
        </h1>
        <div className="flex items-center gap-3">
          <Select value={status} onChange={setStatus} className="w-44 !h-10" options={[{ value: "all", label: "Filter by Status" }, { value: "Pending", label: "Pending" }, { value: "Resolved", label: "Resolved" }]} />
          <Input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search By Name" prefix={<SearchIcon className="mr-2 h-4 w-4 text-slate-400" />} className="w-60 !h-10 !rounded-xl !border-dark-borderLight !bg-dark-input !text-white" />
        </div>
      </div>

      <div className="overflow-x-auto rounded-2xl border border-dark-borderLight bg-dark-card">
        <Table columns={columns} dataSource={rows} rowKey="id" pagination={{ pageSize: 9, showSizeChanger: false, position: ["bottomCenter"] }} className="community-post-table table-border-dividers min-w-[980px]" />
      </div>
    </div>
  );
}

function ReportBadge({ status }: { status: "Pending" | "Resolved" }) {
  return <span className={`inline-flex min-w-[76px] justify-center rounded-full px-3 py-1 text-[11px] font-semibold ${status === "Resolved" ? "bg-[#07472c] text-[#2ce67a]" : "bg-[#59420a] text-[#f4b719]"}`}>{status}</span>;
}

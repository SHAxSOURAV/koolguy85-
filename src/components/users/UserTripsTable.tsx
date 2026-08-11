"use client";

import React from "react";
import Link from "next/link";
import { Table } from "antd";
import type { ColumnsType } from "antd/es/table";
import UserAvatar from "@/components/common/UserAvatar";
import CustomButton from "@/components/common/CustomButton";
import Image from "next/image";

interface TripItem {
  id: string;
  title: string;
  host: string;
  date: string;
  participants: string;
  status: string;
}

const tripTitles = ["Sunrise Fishing Adventure", "Early Morning Angling", "Dawn Bass Expedition", "Morning Fishing Challenge", "Daybreak Bass Quest", "First Light Fishing Experience", "Morning Angling Excursion", "Sunrise Bass Fishing Trip", "Early Morning Fishing"];
const hosts = ["Hannah Wagner", "Finn Richter", "Jonas Weber", "Maximilian Becker", "Emma Braun", "Leon Schäfer", "Alex Müller", "Sophie Schneider", "Mia Krämer"];

const mockTrips: TripItem[] = tripTitles.map((title, i) => ({
  id: `trip-${i + 1}`,
  title,
  host: hosts[i],
  date: "Aug 15, 2025",
  participants: "3 / 5",
  status: "Upcoming",
}));

export default function UserTripsTable() {
  const columns: ColumnsType<TripItem> = [
    {
      title: "Trip Title",
      dataIndex: "title",
      key: "title",
      render: (text, record) => (
        <Link href={`/trips/${record.id}`} className="font-semibold text-white hover:text-primary-lime text-xs transition-colors">
          {text}
        </Link>
      ),
    },
    {
      title: "Host",
      dataIndex: "host",
      key: "host",
      align: "left",
      render: (text) => (
        <div className="flex items-center gap-2">
          <UserAvatar name={text} size="sm" />
          <span className="text-slate-200 text-xs font-medium">{text}</span>
        </div>
      ),
    },
    {
      title: "Date",
      dataIndex: "date",
      key: "date",
      align: "center",
      render: (text) => <span className="text-slate-300 text-xs">{text}</span>,
    },
    {
      title: "Participants",
      dataIndex: "participants",
      key: "participants",
      align: "center",
      render: (text) => <span className="text-slate-300 text-xs font-semibold">{text}</span>,
    },
    {
      title: "Status",
      dataIndex: "status",
      key: "status",
      align: "center",
      render: (text) => (
        <span className="px-2.5 py-1 text-[11px] font-semibold rounded-full bg-[#0c4728]/70 text-[#2ce67a] border border-[#16693d]">
          {text}
        </span>
      ),
    },
    {
      title: "Actions",
      key: "actions",
      align: "center",
      render: (_, record) => (
        <div className="flex items-center justify-center">
          <CustomButton
            title=""
            href={`/trips/${record.id}`}
            variant="secondary"
            icon={<Image src="/eye.svg" alt="View Trip" width={16} height={16} className="w-4 h-4" />}
            className="table-eye-action !p-2.5"
          />
        </div>
      ),
    },
  ];

  return (
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl shadow-none overflow-x-auto">
      <Table
        columns={columns}
        dataSource={mockTrips}
        rowKey="id"
        pagination={{ pageSize: 9, showSizeChanger: false, position: ["bottomCenter"] }}
        className="community-post-table w-full min-w-[700px]"
      />
    </div>
  );
}

"use client";

import React, { useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { Table } from "antd";
import type { ColumnsType } from "antd/es/table";
import UserAvatar from "@/components/common/UserAvatar";
import CustomButton from "@/components/common/CustomButton";
import { useGetUserTripsQuery } from "@/redux/features/content/contentApi";
import type { UserTripItem } from "@/types/content";
import { getApiErrorMessage } from "@/utils/apiError";

interface UserTripsTableProps {
  userId: string;
  userName?: string;
  userAvatar?: string;
}

export default function UserTripsTable({
  userId,
  userName = "Host",
  userAvatar,
}: UserTripsTableProps) {
  const [page, setPage] = useState(1);
  const pageSize = 10;

  const { data, isLoading, isFetching, isError, error, refetch } = useGetUserTripsQuery(
    { userId, page, size: pageSize },
    { skip: !userId }
  );

  const trips = data?.items ?? [];
  const total = data?.total ?? 0;

  const columns: ColumnsType<UserTripItem> = [
    {
      title: "Trip Title",
      key: "title",
      render: (_, record) => {
        const tripId = record.id || record.trip_id;
        const title = record.trip_title || record.trip_tittle || "Untitled Trip";
        return (
          <Link
            href={`/trips/${tripId}`}
            className="font-semibold text-white hover:text-primary-lime text-xs transition-colors line-clamp-1"
          >
            {title}
          </Link>
        );
      },
    },
    {
      title: "Host",
      key: "host",
      align: "left",
      render: (_, record) => {
        const hostName = record.host_name || userName;
        const hostAvatar = record.host_profile_picture || userAvatar;
        return (
          <div className="flex items-center gap-2">
            <UserAvatar name={hostName} size="sm" src={hostAvatar} />
            <span className="text-slate-200 text-xs font-medium whitespace-nowrap">
              {hostName}
            </span>
          </div>
        );
      },
    },
    {
      title: "Date & Time",
      key: "date",
      align: "start",
      render: (_, record) => (
        <span className="text-slate-300 text-xs whitespace-nowrap">
          {record.date ? `${record.date}${record.time ? ` • ${record.time}` : ""}` : "—"}
        </span>
      ),
    },
    {
      title: "Spots / Joined",
      key: "participants",
      align: "start",
      render: (_, record) => (
        <span className="text-slate-300 text-xs font-semibold whitespace-nowrap">
          {record.participant_count ?? 0} joined ({record.open_spots ?? 0} open)
        </span>
      ),
    },
    {
      title: "Status",
      dataIndex: "status",
      key: "status",
      align: "start",
      render: (text) => {
        const statusStr = String(text || "upcoming").toLowerCase();
        const isUpcoming = statusStr === "upcoming";
        const isCompleted = statusStr === "completed";

        const badgeStyle = isUpcoming
          ? "bg-[#0c4728]/70 text-[#2ce67a] border-[#16693d]"
          : isCompleted
            ? "bg-[#15344f]/70 text-[#38bdf8] border-[#1e4976]"
            : "bg-[#3e1f26]/70 text-[#f87171] border-[#7f1d1d]";

        return (
          <span
            className={`px-2.5 py-1 text-[11px] font-semibold rounded-full border uppercase tracking-wider ${badgeStyle}`}
          >
            {text || "upcoming"}
          </span>
        );
      },
    },
    {
      title: "Actions",
      key: "actions",
      align: "start",
      render: (_, record) => {
        const tripId = record.id || record.trip_id;
        return (
          <div className="flex items-center justify-center">
            <CustomButton
              title=""
              href={`/trips/${tripId}`}
              variant="secondary"
              icon={
                <Image
                  src="/eye.svg"
                  alt="View Trip"
                  width={16}
                  height={16}
                  className="w-4 h-4"
                />
              }
              className="table-eye-action !p-2.5"
            />
          </div>
        );
      },
    },
  ];

  if (isError) {
    return (
      <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-8 text-center">
        <p className="text-sm text-red-400 mb-3">
          {getApiErrorMessage(error, "Failed to load fishing trips.")}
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
    <div className="bg-dark-card border border-dark-borderLight rounded-2xl shadow-none overflow-x-auto">
      <Table
        columns={columns}
        dataSource={trips}
        rowKey={(record) => record.id || record.trip_id}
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
              No fishing trips found for this user.
            </div>
          ),
        }}
        className="community-post-table w-full min-w-[700px]"
      />
    </div>
  );
}

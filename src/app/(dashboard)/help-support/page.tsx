"use client";

import React, { useMemo, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Segmented, Select, Table } from "antd";
import type { ColumnsType } from "antd/es/table";
import { EmptyState, ErrorState } from "@/components/common/QueryStateView";
import FaqManager from "@/components/cms/FaqManager";
import SupportStatusBadge from "@/components/cms/SupportStatusBadge";
import { useGetSupportTicketsQuery } from "@/redux/features/cms/cmsApi";
import { getApiErrorMessage } from "@/utils/apiError";
import { formatDate } from "@/utils/user";
import type { SupportTicket } from "@/types/cms";

const PAGE_SIZE = 10;

type Tab = "tickets" | "faqs";
type StatusFilter = "all" | "open" | "resolved";

export default function HelpSupportPage() {
  const router = useRouter();
  const [tab, setTab] = useState<Tab>("tickets");
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [page, setPage] = useState(1);

  const { data, isFetching, isError, error, refetch } = useGetSupportTicketsQuery(
    { page, size: PAGE_SIZE },
    { skip: tab !== "tickets" }
  );

  // The list endpoint has no status param, so this narrows the loaded page only.
  const visibleTickets = useMemo(() => {
    const items = data?.items ?? [];
    if (statusFilter === "all") return items;
    return items.filter((ticket) => ticket.status === statusFilter);
  }, [data, statusFilter]);

  const columns: ColumnsType<SupportTicket> = [
    {
      title: "Contact Reason",
      key: "reason",
      align: "start",
      render: (_value, record) => (
        <Link
          href={`/help-support/${record.id}`}
          className="font-semibold text-white text-xs hover:text-primary-lime transition-colors"
        >
          {record.reason_for_contact || "No reason given"}
        </Link>
      ),
    },
    {
      title: "Message",
      key: "description",
      align: "start",
      render: (_value, record) => (
        <span className="text-slate-300 text-xs line-clamp-2 max-w-md block">
          {record.description || "—"}
        </span>
      ),
    },
    {
      title: "Submitted On",
      key: "submittedOn",
      align: "start",
      render: (_value, record) => (
        <span className="text-slate-300 text-xs">{formatDate(record.created_at)}</span>
      ),
    },
    {
      title: "Status",
      key: "status",
      align: "start",
      render: (_value, record) => <SupportStatusBadge status={record.status} />,
    },
    {
      title: "Actions",
      key: "actions",
      align: "start",
      width: 90,
      render: (_value, record) => (
        <div className="flex items-center justify-start">
          <Link
            href={`/help-support/${record.id}`}
            className="table-eye-action w-9 h-9 text-[#2ce67a] flex items-center justify-center transition-colors"
            title="View Details"
          >
            <Image src="/eye.svg" alt="View Ticket" width={16} height={16} />
          </Link>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-xl font-bold text-white flex items-center gap-2">
          <span
            onClick={() => router.back()}
            className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity"
          >
            <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
          </span>
          Help &amp; support
        </h1>

        <div className="flex items-center gap-3">
          <Segmented<Tab>
            value={tab}
            onChange={setTab}
            options={[
              { value: "tickets", label: "Tickets" },
              { value: "faqs", label: "FAQs" },
            ]}
          />
          {tab === "tickets" && (
            <Select<StatusFilter>
              value={statusFilter}
              onChange={setStatusFilter}
              className="w-44 !h-10"
              options={[
                { value: "all", label: "Filter by Status" },
                { value: "open", label: "Open" },
                { value: "resolved", label: "Resolved" },
              ]}
            />
          )}
        </div>
      </div>

      {tab === "faqs" ? (
        <FaqManager />
      ) : isError ? (
        <ErrorState
          message={getApiErrorMessage(error, "Could not load support tickets.")}
          onRetry={refetch}
        />
      ) : (
        <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-5 shadow-none">
          <div className="overflow-x-auto">
            <Table
              columns={columns}
              dataSource={visibleTickets}
              rowKey="id"
              loading={isFetching}
              pagination={{
                current: page,
                pageSize: PAGE_SIZE,
                total: data?.total ?? 0,
                onChange: setPage,
                position: ["bottomCenter"],
                showSizeChanger: false,
                showTotal: (total, range) => (
                  <span className="text-xs text-slate-400">
                    {range[0]}-{range[1]} of {total} tickets
                  </span>
                ),
              }}
              locale={{
                emptyText: (
                  <EmptyState
                    message={
                      statusFilter === "all"
                        ? "No support tickets yet."
                        : `No ${statusFilter} tickets on this page.`
                    }
                    className="!border-0 !bg-transparent"
                  />
                ),
              }}
              className="table-border-dividers w-full min-w-[650px]"
            />
          </div>
        </div>
      )}
    </div>
  );
}

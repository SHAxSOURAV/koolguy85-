"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { Input, Select, Table, Tooltip } from "antd";
import type { ColumnsType } from "antd/es/table";
import { SearchIcon } from "@/components/icons/HeaderIcons";
import CustomPagination from "@/components/common/CustomPagination";
import UserAvatar from "@/components/common/UserAvatar";
import ReportStatusBadge from "@/components/reports/ReportStatusBadge";
import { EmptyState, ErrorState } from "@/components/common/QueryStateView";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import { useGetReportedPostsQuery } from "@/redux/features/reports/reportsApi";
import { getApiErrorMessage } from "@/utils/apiError";
import { formatDate } from "@/utils/user";
import { moderationSummary } from "@/utils/report";
import type { ReportedPost, ReportStatusFilter } from "@/types/report";

const STATUS_OPTIONS: { value: ReportStatusFilter; label: string }[] = [
  { value: "all", label: "Filter by Status" },
  { value: "pending", label: "Pending" },
  { value: "resolved", label: "Resolved" },
  { value: "dismissed", label: "Dismissed" },
];

export default function ReportedPostsPage() {
  const router = useRouter();
  const [status, setStatus] = useState<ReportStatusFilter>("all");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);

  const debouncedSearch = useDebouncedValue(search);

  useEffect(() => {
    setPage(1);
  }, [status, debouncedSearch, pageSize]);

  const { data, isFetching, isError, error, refetch } = useGetReportedPostsQuery({
    page,
    size: pageSize,
    status,
    search: debouncedSearch.trim() || undefined,
  });

  const columns: ColumnsType<ReportedPost> = useMemo(
    () => [
      {
        title: "Reported Post",
        key: "post",
        align: "start",
        width: 330,
        render: (_value, record) => {
          const flags = moderationSummary(record);
          return (
            <div className="flex items-center gap-3">
              {record.post_image_url ? (
                /* Remote S3 thumbnails: plain img avoids next/image remotePatterns config. */
                /* eslint-disable-next-line @next/next/no-img-element */
                <img
                  src={record.post_image_url}
                  alt="Reported post"
                  className="h-12 w-16 rounded-lg object-cover shrink-0"
                />
              ) : (
                <div className="h-12 w-16 rounded-lg bg-[#021424] border border-dark-borderLight shrink-0" />
              )}
              <div className="min-w-0">
                <span className="max-w-[225px] text-xs leading-4 text-slate-200 line-clamp-2 block">
                  {record.post_title || "No caption"}
                </span>
                {flags.length > 0 && (
                  <span className="mt-1 inline-block text-[10px] font-semibold text-[#ff9f0a]">
                    {flags.join(" · ")}
                  </span>
                )}
              </div>
            </div>
          );
        },
      },
      {
        title: "Reported By",
        key: "reportedBy",
        align: "start",
        width: 210,
        render: (_value, record) => (
          <div className="flex items-center gap-3">
            <UserAvatar
              name={record.reporter_name || "Unknown"}
              size="sm"
              src={record.reporter_avatar || undefined}
            />
            <span className="text-sm text-white whitespace-nowrap">
              {record.reporter_name || "Unknown"}
            </span>
          </div>
        ),
      },
      {
        title: "Author",
        key: "author",
        align: "start",
        width: 190,
        render: (_value, record) => (
          <Tooltip title={record.post_owner_username || undefined}>
            <span
              className={`text-xs whitespace-nowrap ${
                record.is_owner_blocked ? "text-[#ff5252]" : "text-slate-300"
              }`}
            >
              {record.post_owner_name || "Unknown"}
            </span>
          </Tooltip>
        ),
      },
      {
        title: "Report Type",
        dataIndex: "report_type",
        key: "reportType",
        width: 160,
        render: (value: string) => <span className="text-xs text-slate-300">{value || "—"}</span>,
      },
      {
        title: "Reported On",
        key: "reportedOn",
        width: 135,
        render: (_value, record) => (
          <span className="text-xs text-slate-300 whitespace-nowrap">
            {record.reported_on || formatDate(record.created_at)}
          </span>
        ),
      },
      {
        title: "Status",
        key: "status",
        width: 110,
        render: (_value, record) => <ReportStatusBadge status={record.status} />,
      },
      {
        title: "Actions",
        key: "actions",
        align: "start",
        width: 80,
        render: (_value, record) => (
          <Link
            href={`/reported-posts/${record.id}`}
            title="View report details"
            className="table-eye-action flex h-9 w-9 items-center justify-center text-primary-lime"
          >
            <Image src="/eye.svg" alt="View Report" width={17} height={17} />
          </Link>
        ),
      },
    ],
    []
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <h1 className="flex items-center gap-2 text-xl font-bold text-white">
          <span
            onClick={() => router.back()}
            className="cursor-pointer hover:opacity-80 transition-opacity"
          >
            <Image src="/back-array.svg" alt="" width={30} height={30} />
          </span>{" "}
          Reported Posts
        </h1>
        <div className="flex items-center gap-3">
          <Select<ReportStatusFilter>
            value={status}
            onChange={setStatus}
            className="w-44 !h-10"
            options={STATUS_OPTIONS}
          />
          <Input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search post, reporter or author"
            prefix={<SearchIcon className="mr-2 h-4 w-4 text-slate-400" />}
            allowClear
            className="w-64 !h-10 !rounded-xl !border-dark-borderLight !bg-dark-input !text-white"
          />
        </div>
      </div>

      {isError ? (
        <ErrorState
          message={getApiErrorMessage(error, "Could not load reported posts.")}
          onRetry={refetch}
        />
      ) : (
        <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-5 shadow-none">
          <div className="overflow-x-auto">
            <Table
              columns={columns}
              dataSource={data?.items ?? []}
              rowKey="id"
              loading={isFetching}
              pagination={false}
              locale={{
                emptyText: (
                  <EmptyState
                    message={
                      debouncedSearch
                        ? `No reports match "${debouncedSearch}".`
                        : "No reported posts for this filter."
                    }
                    className="!border-0 !bg-transparent"
                  />
                ),
              }}
              className="community-post-table table-border-dividers min-w-[1100px]"
            />
          </div>

          <CustomPagination
            current={page}
            total={data?.total ?? 0}
            pageSize={pageSize}
            pageSizeOptions={[10, 20, 50, 100]}
            onPageChange={setPage}
            onPageSizeChange={setPageSize}
            itemLabel="reports"
            className="mt-4 rounded-xl"
          />
        </div>
      )}
    </div>
  );
}

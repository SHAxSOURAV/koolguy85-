"use client";

import React, { useEffect, useMemo, useState } from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { App, Input, Select, Table } from "antd";
import type { ColumnsType } from "antd/es/table";
import { SearchIcon } from "@/components/icons/HeaderIcons";
import CustomButton from "@/components/common/CustomButton";
import { EmptyState, ErrorState } from "@/components/common/QueryStateView";
import { WarningToaster } from "@/components/toaster";
import AdvertisementActionButtons from "@/components/advertisement/AdvertisementActionButtons";
import AdSettingsModal from "@/components/advertisement/AdSettingsModal";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import CustomPagination from "@/components/common/CustomPagination";
import {
  useDeleteAdvertisementMutation,
  useGetAdvertisementsQuery,
} from "@/redux/features/advertisements/advertisementsApi";
import { getApiErrorMessage } from "@/utils/apiError";
import { adStatusLabel, adStatusTone, formatCount } from "@/utils/advertisement";
import { AD_STATUS_FILTERS, type AdStatusFilter, type Advertisement } from "@/types/advertisement";

const STATUS_OPTIONS = AD_STATUS_FILTERS.map((value) => ({
  value,
  label: value === "All" ? "Filter by Status" : value,
}));

export default function AdvertisementPage() {
  const router = useRouter();
  const { message } = App.useApp();

  const [statusFilter, setStatusFilter] = useState<AdStatusFilter>("All");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [pendingDelete, setPendingDelete] = useState<Advertisement | null>(null);
  const [settingsOpen, setSettingsOpen] = useState(false);

  const debouncedSearch = useDebouncedValue(search);

  useEffect(() => {
    setPage(1);
  }, [statusFilter, debouncedSearch, pageSize]);

  const { data, isFetching, isError, error, refetch } = useGetAdvertisementsQuery({
    page,
    size: pageSize,
    status: statusFilter,
    search: debouncedSearch.trim() || undefined,
  });

  const [deleteAd, { isLoading: isDeleting }] = useDeleteAdvertisementMutation();

  const handleConfirmDelete = async () => {
    if (!pendingDelete) return;
    try {
      await deleteAd(pendingDelete.id).unwrap();
      message.success("Advertisement deleted.");
      setPendingDelete(null);
    } catch (err) {
      message.error(getApiErrorMessage(err, "Could not delete the advertisement."));
    }
  };

  const columns: ColumnsType<Advertisement> = useMemo(
    () => [
      {
        title: "Sl",
        key: "sl",
        align: "start",
        width: 60,
        render: (_value, record, index) => (
          <span className="font-bold text-white text-xs">
            {record.serial_no ?? String((page - 1) * pageSize + index + 1).padStart(2, "0")}
          </span>
        ),
      },
      {
        title: "Banner",
        key: "banner",
        align: "start",
        width: 90,
        render: (_value, record) => (
          <div className="w-14 h-9 rounded-lg border border-dark-borderLight overflow-hidden bg-[#09263e]">
            {record.banner_url && (
              /* Remote S3 asset: plain img avoids next/image remotePatterns config. */
              /* eslint-disable-next-line @next/next/no-img-element */
              <img src={record.banner_url} alt="Ad banner" className="w-full h-full object-cover" />
            )}
          </div>
        ),
      },
      {
        title: "Campaign",
        key: "title",
        align: "start",
        render: (_value, record) => (
          <div className="min-w-0">
            <span className="text-xs font-semibold text-white block truncate max-w-[220px]">
              {record.title || "Untitled campaign"}
            </span>
            <a
              href={record.redirect_url}
              target="_blank"
              rel="noreferrer"
              className="text-[11px] text-slate-400 hover:text-primary-lime truncate max-w-[220px] block"
            >
              {record.redirect_url}
            </a>
          </div>
        ),
      },
      {
        title: "Schedule",
        dataIndex: "schedule",
        key: "schedule",
        align: "start",
        render: (text: string) => <span className="text-slate-300 text-xs">{text || "—"}</span>,
      },
      {
        title: "Engagement",
        key: "engagement",
        align: "start",
        width: 150,
        render: (_value, record) => (
          <span className="text-xs text-slate-300">
            {formatCount(record.impressions_count)} views ·{" "}
            <span className="text-primary-lime font-semibold">
              {formatCount(record.clicks_count)}
            </span>{" "}
            clicks
          </span>
        ),
      },
      {
        title: "Status",
        key: "status",
        align: "start",
        width: 110,
        render: (_value, record) => (
          <span className={`px-3 py-1 rounded-full text-xs font-semibold ${adStatusTone(record.status)}`}>
            {adStatusLabel(record.status)}
          </span>
        ),
      },
      {
        title: "Actions",
        key: "actions",
        align: "start",
        width: 150,
        render: (_value, record) => (
          <AdvertisementActionButtons
            advertisementId={record.id}
            disabled={isDeleting && pendingDelete?.id === record.id}
            onDelete={() => setPendingDelete(record)}
          />
        ),
      },
    ],
    [page, isDeleting, pendingDelete]
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-xl font-bold text-white flex items-center gap-2">
          <span
            onClick={() => router.back()}
            className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity"
          >
            <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
          </span>{" "}
          Advertisement
        </h1>

        <div className="flex flex-wrap items-center gap-3">
          <Input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search title or URL"
            prefix={<SearchIcon className="mr-2 h-4 w-4 text-slate-400" />}
            allowClear
            className="w-56 !h-10 !rounded-xl !border-dark-borderLight !bg-dark-input !text-white"
          />
          <Select<AdStatusFilter>
            value={statusFilter}
            onChange={setStatusFilter}
            className="w-44 !h-10"
            options={STATUS_OPTIONS}
          />
          <CustomButton
            title="Feed Settings"
            onClick={() => setSettingsOpen(true)}
            variant="secondary"
            className="!h-10 !py-0 !px-5 font-bold"
          />
          <CustomButton
            title="Add New"
            href="/advertisement/create"
            variant="primary"
            icon={
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="12" cy="12" r="9" />
                <path d="M12 8v8M8 12h8" />
              </svg>
            }
            className="!h-10 !py-0 !px-6 font-bold"
          />
        </div>
      </div>

      {isError ? (
        <ErrorState
          message={getApiErrorMessage(error, "Could not load advertisements.")}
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
                        ? `No campaigns match "${debouncedSearch}".`
                        : "No advertisement campaigns yet."
                    }
                    className="!border-0 !bg-transparent"
                  />
                ),
              }}
              className="table-border-dividers w-full min-w-[900px]"
            />
          </div>

          <CustomPagination
            current={page}
            total={data?.total ?? 0}
            pageSize={pageSize}
            pageSizeOptions={[10, 20, 50, 100]}
            onPageChange={setPage}
            onPageSizeChange={setPageSize}
            itemLabel="campaigns"
            className="mt-4 rounded-xl"
          />
        </div>
      )}

      <AdSettingsModal isOpen={settingsOpen} onClose={() => setSettingsOpen(false)} />

      <WarningToaster
        isOpen={pendingDelete !== null}
        onClose={() => setPendingDelete(null)}
        onConfirm={handleConfirmDelete}
        loading={isDeleting}
        title="Delete Advertisement !"
        message="Are you sure you want to delete this advertisement? This action is permanent and cannot be undone."
        confirmText="Delete"
      />
    </div>
  );
}

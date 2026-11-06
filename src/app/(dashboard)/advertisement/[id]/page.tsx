"use client";

import React, { useState } from "react";
import Image from "next/image";
import { useParams, useRouter } from "next/navigation";
import { App, Switch } from "antd";
import CustomButton from "@/components/common/CustomButton";
import IdPhotoModal from "@/components/verification/IdPhotoModal";
import { ErrorState, SkeletonBlock } from "@/components/common/QueryStateView";
import { WarningToaster } from "@/components/toaster";
import {
  useDeleteAdvertisementMutation,
  useGetAdvertisementByIdQuery,
  useUpdateAdvertisementMutation,
} from "@/redux/features/advertisements/advertisementsApi";
import { getApiErrorMessage } from "@/utils/apiError";
import { formatDateTime, timeAgo } from "@/utils/datetime";
import { adStatusLabel, adStatusTone, formatCount } from "@/utils/advertisement";
import type { AdClickEvent } from "@/types/advertisement";

function Metric({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="rounded-2xl border border-dark-borderLight bg-[#021424] p-4">
      <span className="text-[11px] text-slate-400 block">{label}</span>
      <span className="text-2xl font-extrabold text-primary-lime block mt-1">{value}</span>
      {hint && <span className="text-[11px] text-slate-500 block mt-0.5">{hint}</span>}
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <span className="text-slate-400 block mb-1">{label}</span>
      {children}
    </div>
  );
}

/** Click rows come back loosely typed; pick whatever identity fields exist. */
function clickLabel(click: AdClickEvent): string {
  return click.user_name || click.user_id || "Anonymous visitor";
}

export default function AdvertisementDetailPage() {
  const router = useRouter();
  const params = useParams<{ id: string }>();
  const adId = params?.id ?? "";
  const { message } = App.useApp();

  const [modalOpen, setModalOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);

  const { data: ad, isLoading, isError, error, refetch } = useGetAdvertisementByIdQuery(adId, {
    skip: !adId,
  });

  const [deleteAd, { isLoading: isDeleting }] = useDeleteAdvertisementMutation();
  const [updateAd, { isLoading: isToggling }] = useUpdateAdvertisementMutation();

  const handleConfirmDelete = async () => {
    setDeleteOpen(false);
    try {
      await deleteAd(adId).unwrap();
      message.success("Advertisement deleted.");
      router.push("/advertisement");
    } catch (err) {
      message.error(getApiErrorMessage(err, "Could not delete the advertisement."));
    }
  };

  const handleToggleActive = async (nextActive: boolean) => {
    try {
      await updateAd({ adId, is_active: nextActive }).unwrap();
      message.success(nextActive ? "Campaign resumed." : "Campaign paused.");
    } catch (err) {
      message.error(getApiErrorMessage(err, "Could not update the campaign."));
    }
  };

  const backButton = (
    <button
      onClick={() => router.back()}
      className="flex items-center gap-2 text-xl font-bold text-white hover:text-primary-lime transition-colors mb-2"
    >
      <span className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity">
        <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
      </span>
      <span>Advertisement</span>
    </button>
  );

  if (isLoading) {
    return (
      <div className="space-y-6">
        {backButton}
        <SkeletonBlock className="h-36 w-56 !rounded-2xl" />
        <SkeletonBlock className="h-28 !rounded-2xl" />
        <SkeletonBlock className="h-64 !rounded-2xl" />
      </div>
    );
  }

  if (isError || !ad) {
    return (
      <div className="space-y-6">
        {backButton}
        <ErrorState
          message={getApiErrorMessage(error, "Could not load this advertisement.")}
          onRetry={refetch}
        />
      </div>
    );
  }

  const progressPercent =
    ad.days_total && ad.days_total > 0
      ? Math.min(100, Math.round(((ad.days_elapsed ?? 0) / ad.days_total) * 100))
      : null;

  return (
    <div className="space-y-6 ">
      {backButton}

      <div className="space-y-6 w-full">
        <div className="flex flex-wrap items-start gap-6">
          <button
            onClick={() => ad.banner_url && setModalOpen(true)}
            disabled={!ad.banner_url}
            className="w-56 h-36 rounded-2xl border border-dark-borderLight overflow-hidden block hover:border-primary-lime transition-all cursor-pointer bg-[#021424] disabled:cursor-default"
          >
            {ad.banner_url && (
              /* eslint-disable-next-line @next/next/no-img-element */
              <img
                src={ad.banner_url}
                alt="Advertisement banner"
                className="w-full h-full object-cover"
              />
            )}
          </button>

          <div className="flex-1 min-w-[260px] space-y-3">
            <div className="flex flex-wrap items-center gap-3">
              <h2 className="text-lg font-bold text-white">
                {ad.title || "Untitled campaign"}
              </h2>
              <span className={`px-3 py-1 rounded-full text-xs font-semibold ${adStatusTone(ad.status)}`}>
                {adStatusLabel(ad.status)}
              </span>
            </div>
            <p className="text-xs text-slate-400">{ad.schedule || "No schedule set"}</p>

            <div className="flex items-center gap-3">
              <Switch
                checked={Boolean(ad.is_active)}
                loading={isToggling}
                onChange={handleToggleActive}
              />
              <span className="text-xs text-slate-300">
                {ad.is_active ? "Campaign is running" : "Campaign is paused"}
              </span>
            </div>

            {progressPercent !== null && (
              <div>
                <div className="h-1.5 w-full rounded-full bg-[#021424] overflow-hidden">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-[#74bf22] to-[#009ce3]"
                    style={{ width: `${progressPercent}%` }}
                  />
                </div>
                <p className="mt-1.5 text-[11px] text-slate-400">
                  Day {ad.days_elapsed ?? 0} of {ad.days_total} · {ad.days_remaining ?? 0} days
                  remaining
                </p>
              </div>
            )}
          </div>
        </div>

        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Metric label="Impressions" value={formatCount(ad.impressions_count)} />
          <Metric label="Clicks" value={formatCount(ad.clicks_count)} />
          <Metric
            label="Unique Clicks"
            value={formatCount(ad.unique_clicks_count)}
            hint="Distinct visitors"
          />
          <Metric
            label="Click-Through Rate"
            value={ad.ctr_display ?? `${(ad.ctr ?? 0).toFixed(2)}%`}
            hint="Clicks per impression"
          />
        </div>

        <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
          <div className="bg-[#021424] px-6 py-3.5 border-b border-dark-border/60">
            <h3 className="text-base font-bold text-white">Advertisement Details</h3>
          </div>
          <div className="p-6 grid grid-cols-1 sm:grid-cols-2 gap-y-6 gap-x-12 text-xs">
            <Field label="Advertisement Redirect URL">
              <a
                href={ad.redirect_url}
                target="_blank"
                rel="noreferrer"
                className="font-semibold text-white underline hover:text-primary-lime break-all"
              >
                {ad.redirect_url}
              </a>
            </Field>
            <Field label="Serial No">
              <span className="font-semibold text-white">{ad.serial_no || "—"}</span>
            </Field>
            <Field label="Start Date">
              <span className="font-semibold text-white">{formatDateTime(ad.start_date)}</span>
            </Field>
            <Field label="End Date">
              <span className="font-semibold text-white">{formatDateTime(ad.end_date)}</span>
            </Field>
            <Field label="Created On">
              <span className="font-semibold text-white">{formatDateTime(ad.created_at)}</span>
            </Field>
            <Field label="Created By">
              <span className="font-semibold text-white">
                {ad.created_by_admin?.full_name || ad.created_by_admin?.email || "—"}
              </span>
            </Field>
          </div>
        </div>

        {ad.recent_clicks && ad.recent_clicks.length > 0 && (
          <div className="bg-dark-card border border-dark-borderLight rounded-2xl overflow-hidden shadow-none">
            <div className="bg-[#021424] px-6 py-3.5 border-b border-dark-border/60">
              <h3 className="text-base font-bold text-white">Recent Clicks</h3>
            </div>
            <div className="divide-y divide-dark-border/40">
              {ad.recent_clicks.slice(0, 10).map((click, index) => (
                <div
                  key={`${click.user_id ?? "anon"}-${index}`}
                  className="flex items-center justify-between gap-4 px-6 py-3 text-xs"
                >
                  <span className="text-white font-semibold truncate">{clickLabel(click)}</span>
                  <div className="flex items-center gap-4 shrink-0">
                    {click.ip_address && (
                      <span className="text-slate-500 font-mono">{click.ip_address}</span>
                    )}
                    <span className="text-slate-400">{timeAgo(click.clicked_at)}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        <div className="flex items-center gap-4 pt-2">
          <CustomButton
            title="Update"
            href={`/advertisement/edit/${ad.id}`}
            variant="primary"
            className="!py-3.5 !px-8 font-bold !rounded-2xl"
          />
          <CustomButton
            title="Delete"
            function={() => setDeleteOpen(true)}
            variant="danger"
            className="!py-3.5 !px-8 font-bold !rounded-2xl"
          />
        </div>
      </div>

      <IdPhotoModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        imageSrc={ad.banner_url ?? undefined}
      />

      <WarningToaster
        isOpen={deleteOpen}
        onClose={() => setDeleteOpen(false)}
        onConfirm={handleConfirmDelete}
        loading={isDeleting}
        title="Delete Advertisement !"
        message="Are you sure you want to delete this advertisement? This action is permanent and cannot be undone."
        confirmText="Delete"
      />
    </div>
  );
}

"use client";

import React, { useEffect, useState } from "react";
import { App, Modal, Switch } from "antd";
import CustomButton from "@/components/common/CustomButton";
import { ErrorState, SkeletonBlock } from "@/components/common/QueryStateView";
import {
  useGetAdSettingsQuery,
  useUpdateAdSettingsMutation,
} from "@/redux/features/advertisements/advertisementsApi";
import { getApiErrorMessage } from "@/utils/apiError";
import { formatDateTime } from "@/utils/datetime";

/** Ranges documented by the API; the inputs enforce them before we submit. */
const FEED_INTERVAL_RANGE = { min: 2, max: 20 };
const MAX_ADS_RANGE = { min: 1, max: 10 };

interface AdSettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export default function AdSettingsModal({ isOpen, onClose }: AdSettingsModalProps) {
  const { message } = App.useApp();

  const [feedInterval, setFeedInterval] = useState(5);
  const [maxAdsPerPage, setMaxAdsPerPage] = useState(3);
  const [isEnabled, setIsEnabled] = useState(true);
  const [formError, setFormError] = useState<string | null>(null);

  const { data, isLoading, isError, error, refetch } = useGetAdSettingsQuery(undefined, {
    skip: !isOpen,
  });
  const [updateSettings, { isLoading: isSaving }] = useUpdateAdSettingsMutation();

  useEffect(() => {
    if (!data) return;
    setFeedInterval(data.ad_feed_interval);
    setMaxAdsPerPage(data.max_ads_per_page);
    setIsEnabled(data.is_ad_enabled);
  }, [data]);

  const handleSave = async () => {
    setFormError(null);

    if (feedInterval < FEED_INTERVAL_RANGE.min || feedInterval > FEED_INTERVAL_RANGE.max) {
      setFormError(
        `Feed interval must be between ${FEED_INTERVAL_RANGE.min} and ${FEED_INTERVAL_RANGE.max}.`
      );
      return;
    }
    if (maxAdsPerPage < MAX_ADS_RANGE.min || maxAdsPerPage > MAX_ADS_RANGE.max) {
      setFormError(`Max ads per page must be between ${MAX_ADS_RANGE.min} and ${MAX_ADS_RANGE.max}.`);
      return;
    }

    try {
      await updateSettings({
        ad_feed_interval: feedInterval,
        max_ads_per_page: maxAdsPerPage,
        is_ad_enabled: isEnabled,
      }).unwrap();
      message.success("Ad placement settings updated.");
      onClose();
    } catch (err) {
      setFormError(getApiErrorMessage(err, "Could not update the settings."));
    }
  };

  return (
    <Modal open={isOpen} onCancel={onClose} footer={null} centered width={520}>
      <div className="bg-[#041c2e] border border-dark-borderLight rounded-2xl p-6 space-y-5">
        <div>
          <h3 className="text-lg font-bold text-white">Ad Placement Settings</h3>
          <p className="text-xs text-slate-400 mt-1">
            Controls how sponsored cards are inserted into community feeds.
          </p>
        </div>

        {isError ? (
          <ErrorState
            message={getApiErrorMessage(error, "Could not load the ad settings.")}
            onRetry={refetch}
          />
        ) : isLoading ? (
          <>
            <SkeletonBlock className="h-12" />
            <SkeletonBlock className="h-12" />
            <SkeletonBlock className="h-12" />
          </>
        ) : (
          <>
            <div className="flex items-center justify-between rounded-xl border border-dark-borderLight bg-[#021424] px-4 py-3">
              <div>
                <span className="text-xs font-semibold text-white block">Sponsored ads enabled</span>
                <span className="text-[11px] text-slate-400">
                  Turning this off hides ads across every feed.
                </span>
              </div>
              <Switch checked={isEnabled} onChange={setIsEnabled} />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-2">
                Posts between each ad
              </label>
              <input
                type="number"
                min={FEED_INTERVAL_RANGE.min}
                max={FEED_INTERVAL_RANGE.max}
                value={feedInterval}
                onChange={(e) => setFeedInterval(Number(e.target.value))}
                className="w-32 h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none text-sm"
              />
              <p className="mt-1 text-[11px] text-slate-500">
                {FEED_INTERVAL_RANGE.min}–{FEED_INTERVAL_RANGE.max}. An ad card appears after every{" "}
                {feedInterval} regular posts.
              </p>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-2">
                Max ads per feed page
              </label>
              <input
                type="number"
                min={MAX_ADS_RANGE.min}
                max={MAX_ADS_RANGE.max}
                value={maxAdsPerPage}
                onChange={(e) => setMaxAdsPerPage(Number(e.target.value))}
                className="w-32 h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none text-sm"
              />
              <p className="mt-1 text-[11px] text-slate-500">
                {MAX_ADS_RANGE.min}–{MAX_ADS_RANGE.max} ads per page.
              </p>
            </div>

            {data?.updated_at && (
              <p className="text-[11px] text-slate-500">
                Last updated: {formatDateTime(data.updated_at)}
              </p>
            )}

            {formError && (
              <p className="text-xs text-red-400 bg-red-500/10 border border-red-500/30 rounded-lg px-3 py-2">
                {formError}
              </p>
            )}

            <div className="flex items-center gap-3">
              <CustomButton
                title="Save Settings"
                onClick={handleSave}
                variant="primary"
                loading={isSaving}
                className="!w-auto !inline-flex !text-white"
              />
              <CustomButton
                title="Cancel"
                onClick={onClose}
                variant="secondary"
                className="!w-auto !inline-flex"
              />
            </div>
          </>
        )}
      </div>
    </Modal>
  );
}

"use client";

import React from "react";
import { useParams } from "next/navigation";
import AdvertisementForm from "@/components/advertisement/AdvertisementForm";
import { ErrorState, SkeletonBlock } from "@/components/common/QueryStateView";
import {
  useGetAdvertisementByIdQuery,
  useUpdateAdvertisementMutation,
} from "@/redux/features/advertisements/advertisementsApi";
import { getApiErrorMessage } from "@/utils/apiError";
import { toIsoEnd, toIsoStart } from "@/utils/advertisement";

export default function EditAdvertisementPage() {
  const params = useParams<{ id: string }>();
  const adId = params?.id ?? "";

  const { data, isLoading, isError, error, refetch } = useGetAdvertisementByIdQuery(adId, {
    skip: !adId,
  });
  const [updateAd, { isLoading: isSaving }] = useUpdateAdvertisementMutation();

  if (isLoading) {
    return (
      <div className="space-y-6">
        <SkeletonBlock className="h-8 w-48" />
        <SkeletonBlock className="h-[520px] !rounded-2xl" />
      </div>
    );
  }

  if (isError || !data) {
    return (
      <ErrorState
        message={getApiErrorMessage(error, "Could not load this advertisement.")}
        onRetry={refetch}
      />
    );
  }

  return (
    <AdvertisementForm
      mode="edit"
      heading="Update Advertisement"
      description="Modify the advertisement details below. Your changes will be applied immediately or according to the selected schedule."
      submitLabel="Save The Changes"
      confirmTitle="Update Advertisement !"
      confirmMessage="Are you sure you want to save the changes to this advertisement? The updated information will be reflected immediately or according to the scheduled dates."
      advertisement={data}
      isSaving={isSaving}
      onSubmit={({ file, title, redirectUrl, startDate, endDate }) =>
        updateAd({
          adId,
          // Only send a banner when the admin actually picked a new one.
          file: file ?? undefined,
          redirect_url: redirectUrl,
          start_date: toIsoStart(startDate),
          end_date: toIsoEnd(endDate),
          title: title || undefined,
        }).unwrap()
      }
    />
  );
}

"use client";

import React from "react";
import AdvertisementForm from "@/components/advertisement/AdvertisementForm";
import { useCreateAdvertisementMutation } from "@/redux/features/advertisements/advertisementsApi";
import { toIsoEnd, toIsoStart } from "@/utils/advertisement";

export default function CreateAdvertisementPage() {
  const [createAd, { isLoading }] = useCreateAdvertisementMutation();

  return (
    <AdvertisementForm
      mode="create"
      heading="Create New Advertisement"
      description="Fill in the advertisement details below to create a new campaign and schedule when it will appear in the application."
      submitLabel="Publish"
      confirmTitle="Publish Advertisement !"
      confirmMessage="Are you sure you want to publish this advertisement? It will become visible according to the selected schedule."
      isSaving={isLoading}
      onSubmit={({ file, title, redirectUrl, startDate, endDate }) =>
        createAd({
          // The form guarantees a file before submitting in create mode.
          file: file as File,
          redirect_url: redirectUrl,
          start_date: toIsoStart(startDate),
          end_date: toIsoEnd(endDate),
          title: title || undefined,
        }).unwrap()
      }
    />
  );
}

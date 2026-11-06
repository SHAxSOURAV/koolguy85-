"use client";

import React from "react";
import CmsDocumentEditor from "@/components/cms/CmsDocumentEditor";
import {
  useGetPrivacyPolicyQuery,
  useUpdatePrivacyPolicyMutation,
} from "@/redux/features/cms/cmsApi";

export default function PrivacyPolicyPage() {
  const { data, isLoading, isError, error, refetch } = useGetPrivacyPolicyQuery();
  const [updatePrivacy, { isLoading: isSaving }] = useUpdatePrivacyPolicyMutation();

  return (
    <CmsDocumentEditor
      pageTitle="Privacy Policy"
      cardTitle="Privacy & Data Policy"
      confirmTitle="Update Privacy Policy !"
      confirmMessage="Are you sure you want to update the Privacy Policy? These changes will apply immediately to all users."
      document={data}
      isLoading={isLoading}
      isError={isError}
      error={error}
      refetch={refetch}
      onSave={(payload) => updatePrivacy(payload).unwrap()}
      isSaving={isSaving}
    />
  );
}

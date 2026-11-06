"use client";

import React from "react";
import CmsDocumentEditor from "@/components/cms/CmsDocumentEditor";
import {
  useGetTermsAndConditionsQuery,
  useUpdateTermsAndConditionsMutation,
} from "@/redux/features/cms/cmsApi";

export default function TermsConditionsPage() {
  const { data, isLoading, isError, error, refetch } = useGetTermsAndConditionsQuery();
  const [updateTerms, { isLoading: isSaving }] = useUpdateTermsAndConditionsMutation();

  return (
    <CmsDocumentEditor
      pageTitle="Terms & Conditions"
      cardTitle="Platform Terms & Conditions"
      confirmTitle="Update Terms & Conditions !"
      confirmMessage="Are you sure you want to update the Terms & Conditions? These changes will apply immediately to all users."
      document={data}
      isLoading={isLoading}
      isError={isError}
      error={error}
      refetch={refetch}
      onSave={(payload) => updateTerms(payload).unwrap()}
      isSaving={isSaving}
    />
  );
}

"use client";

import React, { useEffect, useState } from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { App } from "antd";
import CustomButton from "@/components/common/CustomButton";
import RichTextEditor from "@/components/common/RichTextEditor";
import { ErrorState, SkeletonBlock } from "@/components/common/QueryStateView";
import { WarningToaster } from "@/components/toaster";
import { getApiErrorMessage } from "@/utils/apiError";
import type { CmsDocument } from "@/types/cms";

interface CmsDocumentEditorProps {
  pageTitle: string;
  cardTitle: string;
  confirmTitle: string;
  confirmMessage: string;
  document?: CmsDocument;
  isLoading: boolean;
  isError: boolean;
  error: unknown;
  refetch: () => void;
  onSave: (payload: CmsDocument) => Promise<unknown>;
  isSaving: boolean;
}

/** Today in the same "14 March 2026" shape the API's examples use. */
function todayLabel(): string {
  return new Date().toLocaleDateString("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

/**
 * Shared shell for the two CMS long-form documents (Terms, Privacy). They have
 * an identical contract, so the only differences are the copy passed in.
 */
export default function CmsDocumentEditor({
  pageTitle,
  cardTitle,
  confirmTitle,
  confirmMessage,
  document,
  isLoading,
  isError,
  error,
  refetch,
  onSave,
  isSaving,
}: CmsDocumentEditorProps) {
  const router = useRouter();
  const { message } = App.useApp();

  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [toasterOpen, setToasterOpen] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);

  // Seed the form from the API, and re-seed after a refetch.
  useEffect(() => {
    if (!document) return;
    setTitle(document.title ?? "");
    setContent(document.content ?? "");
  }, [document]);

  const isDirty =
    document !== undefined &&
    (title !== (document.title ?? "") || content !== (document.content ?? ""));

  const handleOpenConfirm = () => {
    setSaveError(null);
    if (!title.trim()) {
      setSaveError("The document title cannot be empty.");
      return;
    }
    if (!content.trim()) {
      setSaveError("The document content cannot be empty.");
      return;
    }
    setToasterOpen(true);
  };

  const handleConfirmSave = async () => {
    setToasterOpen(false);
    try {
      await onSave({
        title: title.trim(),
        content,
        // The API stores this as a display string, so we stamp it on save.
        last_updated: todayLabel(),
      });
      message.success(`${pageTitle} updated successfully.`);
    } catch (err) {
      setSaveError(getApiErrorMessage(err, `Could not update the ${pageTitle}.`));
    }
  };

  const header = (
    <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
      <h1 className="text-xl font-bold text-white flex items-center gap-2">
        <span
          onClick={() => router.back()}
          className="flex items-center justify-center cursor-pointer hover:opacity-80 transition-opacity"
        >
          <Image src="/back-array.svg" alt="Back" width={32} height={32} className="w-8 h-8" />
        </span>
        {pageTitle}
      </h1>
      {!isLoading && !isError && (
        <CustomButton
          title="Save changes"
          onClick={handleOpenConfirm}
          variant="primary"
          loading={isSaving}
          disabled={!isDirty}
        />
      )}
    </div>
  );

  if (isLoading) {
    return (
      <div className="space-y-6">
        {header}
        <SkeletonBlock className="h-[420px] !rounded-2xl" />
      </div>
    );
  }

  if (isError) {
    return (
      <div className="space-y-6">
        {header}
        <ErrorState
          message={getApiErrorMessage(error, `Could not load the ${pageTitle}.`)}
          onRetry={refetch}
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {header}

      <div className="bg-dark-card border border-dark-borderLight rounded-2xl p-6 shadow-none space-y-4">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div className="flex-1">
            <label className="block text-xs font-semibold text-slate-300 mb-2">
              Document Title
            </label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder={cardTitle}
              className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white placeholder-slate-500 focus:border-primary-lime outline-none text-sm"
            />
          </div>
          {document?.last_updated && (
            <p className="text-xs text-slate-400 sm:pb-3 whitespace-nowrap">
              Last updated: <span className="text-slate-200 font-semibold">{document.last_updated}</span>
            </p>
          )}
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-300 mb-2">Content</label>
          <RichTextEditor
            value={content}
            onChange={setContent}
            placeholder={`Write the ${pageTitle.toLowerCase()} here…`}
          />
        </div>

        {saveError && (
          <p className="text-xs text-red-400 bg-red-500/10 border border-red-500/30 rounded-lg px-3 py-2">
            {saveError}
          </p>
        )}

        {isDirty && (
          <p className="text-xs text-slate-400">You have unsaved changes.</p>
        )}
      </div>

      <WarningToaster
        isOpen={toasterOpen}
        onClose={() => setToasterOpen(false)}
        onConfirm={handleConfirmSave}
        loading={isSaving}
        title={confirmTitle}
        message={confirmMessage}
      />
    </div>
  );
}

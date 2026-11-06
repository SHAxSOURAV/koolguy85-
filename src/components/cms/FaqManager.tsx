"use client";

import React, { useState } from "react";
import { App, Modal } from "antd";
import CustomButton from "@/components/common/CustomButton";
import { EmptyState, ErrorState, SkeletonBlock } from "@/components/common/QueryStateView";
import { WarningToaster } from "@/components/toaster";
import {
  useCreateFaqMutation,
  useDeleteFaqMutation,
  useGetFaqsQuery,
  useUpdateFaqMutation,
} from "@/redux/features/cms/cmsApi";
import { getApiErrorMessage } from "@/utils/apiError";
import type { Faq } from "@/types/cms";

interface FaqForm {
  question: string;
  answer: string;
  order: number;
}

const EMPTY_FORM: FaqForm = { question: "", answer: "", order: 0 };

export default function FaqManager() {
  const { message } = App.useApp();

  const [editorOpen, setEditorOpen] = useState(false);
  const [editingFaq, setEditingFaq] = useState<Faq | null>(null);
  const [form, setForm] = useState<FaqForm>(EMPTY_FORM);
  const [formError, setFormError] = useState<string | null>(null);
  const [pendingDelete, setPendingDelete] = useState<Faq | null>(null);

  const { data: faqs, isLoading, isError, error, refetch } = useGetFaqsQuery();
  const [createFaq, { isLoading: isCreating }] = useCreateFaqMutation();
  const [updateFaq, { isLoading: isUpdating }] = useUpdateFaqMutation();
  const [deleteFaq, { isLoading: isDeleting }] = useDeleteFaqMutation();
  const isSaving = isCreating || isUpdating;

  const openCreate = () => {
    setEditingFaq(null);
    // Append to the end of the current ordering by default.
    setForm({ ...EMPTY_FORM, order: (faqs?.length ?? 0) + 1 });
    setFormError(null);
    setEditorOpen(true);
  };

  const openEdit = (faq: Faq) => {
    setEditingFaq(faq);
    setForm({ question: faq.question, answer: faq.answer, order: faq.order });
    setFormError(null);
    setEditorOpen(true);
  };

  const handleSave = async () => {
    setFormError(null);
    if (!form.question.trim() || !form.answer.trim()) {
      setFormError("Both the question and the answer are required.");
      return;
    }

    const payload = {
      question: form.question.trim(),
      answer: form.answer.trim(),
      order: Number.isFinite(form.order) ? form.order : 0,
    };

    try {
      if (editingFaq) {
        await updateFaq({ faqId: editingFaq.id, ...payload }).unwrap();
        message.success("FAQ updated.");
      } else {
        await createFaq(payload).unwrap();
        message.success("FAQ created.");
      }
      setEditorOpen(false);
    } catch (err) {
      setFormError(getApiErrorMessage(err, "Could not save the FAQ."));
    }
  };

  const handleConfirmDelete = async () => {
    if (!pendingDelete) return;
    try {
      await deleteFaq(pendingDelete.id).unwrap();
      message.success("FAQ deleted.");
      setPendingDelete(null);
    } catch (err) {
      message.error(getApiErrorMessage(err, "Could not delete the FAQ."));
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h3 className="text-base font-bold text-white">Frequently Asked Questions</h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Shown to users in the app&apos;s help section, sorted by order.
          </p>
        </div>
        <CustomButton
          title="Add FAQ"
          onClick={openCreate}
          variant="primary"
          className="!py-2.5 !px-5 !text-xs font-bold"
        />
      </div>

      {isError ? (
        <ErrorState
          message={getApiErrorMessage(error, "Could not load the FAQs.")}
          onRetry={refetch}
        />
      ) : isLoading ? (
        <div className="flex flex-col gap-3" aria-busy="true" aria-label="Loading FAQs">
          {Array.from({ length: 3 }).map((_, index) => (
            <SkeletonBlock key={index} className="h-20 !rounded-2xl" />
          ))}
        </div>
      ) : !faqs?.length ? (
        <EmptyState message="No FAQs yet. Add the first one to get started." />
      ) : (
        <div className="flex flex-col gap-3">
          {faqs.map((faq) => (
            <div
              key={faq.id}
              className="bg-dark-card border border-dark-borderLight rounded-2xl p-5 flex items-start justify-between gap-4"
            >
              <div className="min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-[10px] font-bold text-slate-400 bg-[#021424] border border-dark-borderLight rounded-md px-1.5 py-0.5">
                    #{faq.order}
                  </span>
                  <h4 className="text-sm font-bold text-white">{faq.question}</h4>
                </div>
                <p className="text-xs text-slate-300 leading-relaxed whitespace-pre-line">
                  {faq.answer}
                </p>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                <CustomButton
                  title="Edit"
                  onClick={() => openEdit(faq)}
                  variant="secondary"
                  className="!py-2 !px-4 !text-xs"
                />
                <CustomButton
                  title="Delete"
                  onClick={() => setPendingDelete(faq)}
                  variant="danger"
                  className="!py-2 !px-4 !text-xs"
                />
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal
        open={editorOpen}
        onCancel={() => setEditorOpen(false)}
        footer={null}
        centered
        width={560}
        destroyOnClose
      >
        <div className="bg-[#041c2e] border border-dark-borderLight rounded-2xl p-6 space-y-5">
          <h3 className="text-lg font-bold text-white">
            {editingFaq ? "Edit FAQ" : "Add FAQ"}
          </h3>

          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-2">Question</label>
            <input
              type="text"
              value={form.question}
              onChange={(e) => setForm((prev) => ({ ...prev, question: e.target.value }))}
              placeholder="How do I verify my angler identity?"
              className="w-full h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white placeholder-slate-500 focus:border-primary-lime outline-none text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-2">Answer</label>
            <textarea
              value={form.answer}
              onChange={(e) => setForm((prev) => ({ ...prev, answer: e.target.value }))}
              rows={5}
              placeholder="Explain the steps the user needs to follow."
              className="w-full resize-none rounded-xl bg-[#021424] border border-[#0a3452] px-4 py-3 text-xs text-white placeholder-slate-500 focus:border-primary-lime outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-2">
              Display order
            </label>
            <input
              type="number"
              min={0}
              value={form.order}
              onChange={(e) => setForm((prev) => ({ ...prev, order: Number(e.target.value) }))}
              className="w-32 h-11 px-4 rounded-xl bg-[#021424] border border-[#0a3452] text-white focus:border-primary-lime outline-none text-sm"
            />
          </div>

          {formError && (
            <p className="text-xs text-red-400 bg-red-500/10 border border-red-500/30 rounded-lg px-3 py-2">
              {formError}
            </p>
          )}

          <div className="flex items-center gap-3">
            <CustomButton
              title={editingFaq ? "Save Changes" : "Create FAQ"}
              onClick={handleSave}
              variant="primary"
              loading={isSaving}
              className="!w-auto !inline-flex !text-white"
            />
            <CustomButton
              title="Cancel"
              onClick={() => setEditorOpen(false)}
              variant="secondary"
              className="!w-auto !inline-flex"
            />
          </div>
        </div>
      </Modal>

      <WarningToaster
        isOpen={pendingDelete !== null}
        onClose={() => setPendingDelete(null)}
        onConfirm={handleConfirmDelete}
        loading={isDeleting}
        title="Delete FAQ !"
        message="Are you sure you want to delete this FAQ? It will be removed from the app's help section immediately."
        confirmText="Delete"
      />
    </div>
  );
}

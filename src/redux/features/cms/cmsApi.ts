import { baseApi } from "@/redux/api/baseApi";
import { cleanParams } from "@/redux/api/queryParams";
import type { MessageResponse } from "@/types/auth";
import type { Paginated } from "@/types/admin";
import type {
  CmsDocument,
  CmsDocumentPayload,
  Faq,
  FaqPayload,
  LegalCompanyInfo,
  ReplySupportTicketPayload,
  SupportTicket,
  UpdateFaqPayload,
} from "@/types/cms";

const TERMS_TAG = { type: "Legal" as const, id: "TERMS" };
const PRIVACY_TAG = { type: "Legal" as const, id: "PRIVACY" };
const COMPANY_TAG = { type: "Legal" as const, id: "COMPANY" };
const FAQ_LIST_TAG = { type: "Legal" as const, id: "FAQS" };
const TICKET_LIST_TAG = { type: "Support" as const, id: "LIST" };

export const cmsApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    /* ----------------------------- documents ----------------------------- */

    getTermsAndConditions: builder.query<CmsDocument, void>({
      query: () => "/admin/cms/terms-and-conditions",
      providesTags: [TERMS_TAG],
    }),

    updateTermsAndConditions: builder.mutation<CmsDocument, CmsDocumentPayload>({
      query: (body) => ({
        url: "/admin/cms/terms-and-conditions",
        method: "PUT",
        body,
      }),
      invalidatesTags: [TERMS_TAG],
    }),

    getPrivacyPolicy: builder.query<CmsDocument, void>({
      query: () => "/admin/cms/privacy-policy",
      providesTags: [PRIVACY_TAG],
    }),

    updatePrivacyPolicy: builder.mutation<CmsDocument, CmsDocumentPayload>({
      query: (body) => ({
        url: "/admin/cms/privacy-policy",
        method: "PUT",
        body,
      }),
      invalidatesTags: [PRIVACY_TAG],
    }),

    getLegalCompanyInfo: builder.query<LegalCompanyInfo, void>({
      query: () => "/admin/cms/legal-company-info",
      providesTags: [COMPANY_TAG],
    }),

    updateLegalCompanyInfo: builder.mutation<LegalCompanyInfo, LegalCompanyInfo>({
      query: (body) => ({
        url: "/admin/cms/legal-company-info",
        method: "PUT",
        body,
      }),
      invalidatesTags: [COMPANY_TAG],
    }),

    /* -------------------------------- FAQs ------------------------------- */

    // Returns a bare array, not a paginated envelope.
    getFaqs: builder.query<Faq[], void>({
      query: () => "/admin/cms/faqs",
      providesTags: (result) => [
        FAQ_LIST_TAG,
        ...(result ?? []).map((faq) => ({ type: "Legal" as const, id: `FAQ-${faq.id}` })),
      ],
    }),

    createFaq: builder.mutation<Faq, FaqPayload>({
      query: (body) => ({
        url: "/admin/cms/faqs",
        method: "POST",
        body,
      }),
      invalidatesTags: [FAQ_LIST_TAG],
    }),

    updateFaq: builder.mutation<Faq, UpdateFaqPayload>({
      query: ({ faqId, ...body }) => ({
        url: `/admin/cms/faqs/${faqId}`,
        method: "PUT",
        body,
      }),
      invalidatesTags: (_r, _e, { faqId }) => [FAQ_LIST_TAG, { type: "Legal", id: `FAQ-${faqId}` }],
    }),

    deleteFaq: builder.mutation<MessageResponse, string>({
      query: (faqId) => ({
        url: `/admin/cms/faqs/${faqId}`,
        method: "DELETE",
      }),
      invalidatesTags: [FAQ_LIST_TAG],
    }),

    /* --------------------------- support tickets -------------------------- */

    getSupportTickets: builder.query<Paginated<SupportTicket>, { page?: number; size?: number } | void>({
      query: (params) => ({
        url: "/admin/cms/support-tickets",
        params: cleanParams({ page: 1, size: 20, ...(params ?? {}) }),
      }),
      providesTags: (result) => [
        TICKET_LIST_TAG,
        ...(result?.items ?? []).map((ticket) => ({ type: "Support" as const, id: ticket.id })),
      ],
    }),

    replySupportTicket: builder.mutation<SupportTicket, ReplySupportTicketPayload>({
      query: ({ ticketId, ...body }) => ({
        url: `/admin/cms/support-tickets/${ticketId}/reply`,
        method: "POST",
        body,
      }),
      invalidatesTags: (_r, _e, { ticketId }) => [
        TICKET_LIST_TAG,
        { type: "Support", id: ticketId },
        { type: "Dashboard", id: "STATS" },
      ],
    }),
  }),
});

export const {
  useGetTermsAndConditionsQuery,
  useUpdateTermsAndConditionsMutation,
  useGetPrivacyPolicyQuery,
  useUpdatePrivacyPolicyMutation,
  useGetLegalCompanyInfoQuery,
  useUpdateLegalCompanyInfoMutation,
  useGetFaqsQuery,
  useCreateFaqMutation,
  useUpdateFaqMutation,
  useDeleteFaqMutation,
  useGetSupportTicketsQuery,
  useReplySupportTicketMutation,
} = cmsApi;

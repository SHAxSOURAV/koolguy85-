/** Terms & Conditions and Privacy Policy share one document shape. */
export interface CmsDocument {
  title: string;
  last_updated: string;
  content: string;
}

export type CmsDocumentPayload = CmsDocument;

export interface LegalCompanyInfo {
  company_name: string;
  business_type: string;
  registered_address: string;
  jurisdiction: string;
  contact_email: string;
  official_website: string;
}

export interface Faq {
  id: string;
  question: string;
  answer: string;
  order: number;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface FaqPayload {
  question: string;
  answer: string;
  order: number;
}

export interface UpdateFaqPayload extends FaqPayload {
  faqId: string;
}

export const SUPPORT_TICKET_STATUSES = ["open", "resolved"] as const;

export type SupportTicketStatus = (typeof SUPPORT_TICKET_STATUSES)[number];

export interface SupportTicket {
  id: string;
  user_id?: string | null;
  reason_for_contact?: string | null;
  description?: string | null;
  status: SupportTicketStatus | string;
  admin_reply?: string | null;
  replied_at?: string | null;
  created_at?: string | null;
}

export interface ReplySupportTicketPayload {
  ticketId: string;
  admin_reply: string;
  status: SupportTicketStatus;
}

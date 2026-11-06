export interface CMSDocumentResponse {
  title: string;
  last_updated: string;
  content: string;
}

const API_BASE_URL =
  process.env.INTERNAL_API_URL ||
  process.env.NEXT_PUBLIC_API_URL ||
  (process.env.NODE_ENV === "production"
    ? "https://api.reelcirclefishing.com"
    : "http://localhost:7777");

/**
 * Fetch Terms & Conditions from Backend API.
 * Uses Next.js ISR (revalidate every 60s) to keep public pages fresh and fast.
 */
export async function getTermsAndConditions(): Promise<CMSDocumentResponse | null> {
  try {
    const res = await fetch(`${API_BASE_URL}/api/v1/profile/terms-and-conditions`, {
      next: { revalidate: 60 },
    });
    if (!res.ok) {
      console.warn(`[CMS] Terms API returned status ${res.status}`);
      return null;
    }
    return (await res.json()) as CMSDocumentResponse;
  } catch (error) {
    console.warn("[CMS] Unable to connect to backend for Terms & Conditions:", error);
    return null;
  }
}

/**
 * Fetch Privacy Policy from Backend API.
 * Uses Next.js ISR (revalidate every 60s) to keep public pages fresh and fast.
 */
export async function getPrivacyPolicy(): Promise<CMSDocumentResponse | null> {
  try {
    const res = await fetch(`${API_BASE_URL}/api/v1/profile/privacy-policy`, {
      next: { revalidate: 60 },
    });
    if (!res.ok) {
      console.warn(`[CMS] Privacy Policy API returned status ${res.status}`);
      return null;
    }
    return (await res.json()) as CMSDocumentResponse;
  } catch (error) {
    console.warn("[CMS] Unable to connect to backend for Privacy Policy:", error);
    return null;
  }
}

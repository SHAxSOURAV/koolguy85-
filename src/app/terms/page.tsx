import { LegalDocument } from "@/components/legal/LegalDocument";
import { termsData } from "@/components/legal/legalData";
import { getTermsAndConditions } from "@/lib/api";

export const metadata = {
  title: "Terms & Conditions | Marine Social Navigation",
  description: "Terms & Conditions for Marine Social Navigation platform.",
};

export default async function TermsPage() {
  const data = await getTermsAndConditions();

  return (
    <main>
      <LegalDocument
        title={data?.title || termsData.title}
        lastUpdated={data?.last_updated || termsData.lastUpdated}
        content={data?.content}
        intro={termsData.intro}
        sections={termsData.sections}
      />
    </main>
  );
}

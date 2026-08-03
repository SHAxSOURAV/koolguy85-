import { LegalDocument } from "@/components/legal/LegalDocument";
import { termsData } from "@/components/legal/legalData";

export const metadata = {
  title: "Terms & Conditions | ReelCircle Fishing",
  description: "Terms & Conditions for ReelCircle Fishing platform.",
};

export default function TermsPage() {
  return (
    <main>
      <LegalDocument {...termsData} />
    </main>
  );
}

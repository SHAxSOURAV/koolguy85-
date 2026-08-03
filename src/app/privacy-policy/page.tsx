import { LegalDocument } from "@/components/legal/LegalDocument";
import { privacyData } from "@/components/legal/legalData";

export const metadata = {
  title: "Privacy Policy | ReelCircle Fishing",
  description: "Privacy Policy for ReelCircle Fishing platform.",
};

export default function PrivacyPolicyPage() {
  return (
    <main>
      <LegalDocument {...privacyData} />
    </main>
  );
}

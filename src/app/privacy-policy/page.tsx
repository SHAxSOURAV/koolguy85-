import { LegalDocument } from "@/components/legal/LegalDocument";
import { privacyData } from "@/components/legal/legalData";
import { getPrivacyPolicy } from "@/lib/api";

export const metadata = {
  title: "Privacy Policy | Marine Social Navigation",
  description: "Privacy Policy for Marine Social Navigation platform.",
};

export default async function PrivacyPolicyPage() {
  const data = await getPrivacyPolicy();

  return (
    <main>
      <LegalDocument
        title={data?.title || privacyData.title}
        lastUpdated={data?.last_updated || privacyData.lastUpdated}
        content={data?.content}
        intro={privacyData.intro}
        sections={privacyData.sections}
      />
    </main>
  );
}

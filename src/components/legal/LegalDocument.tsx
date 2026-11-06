interface LegalSection {
  title: string;
  content: string;
}

interface LegalDocumentProps {
  title: string;
  lastUpdated: string;
  intro?: string;
  sections?: LegalSection[];
  content?: string;
}

export function LegalDocument({
  title,
  lastUpdated,
  intro,
  sections,
  content,
}: LegalDocumentProps) {
  return (
    <section className="bg-primary py-16 text-white max-[600px]:py-10 min-h-[70vh]">
      <div className="container mx-auto px-6 max-[600px]:px-4 max-w-4xl">
        <h1 className="m-0 text-3xl font-extrabold tracking-tight max-[600px]:text-2xl">
          {title}
        </h1>
        <p className="mt-1 text-sm font-medium text-theme-muted">
          Last Updated: {lastUpdated}
        </p>

        {content && content.trim().length > 0 ? (
          <div
            className="legal-html-content mt-8 text-sm font-medium leading-relaxed text-[#cdd8e0] space-y-4"
            dangerouslySetInnerHTML={{ __html: content }}
          />
        ) : (
          <>
            {intro && (
              <p className="mt-6 text-sm font-medium leading-relaxed text-[#cdd8e0]">
                {intro}
              </p>
            )}

            {sections && sections.length > 0 && (
              <div className="mt-8 flex flex-col gap-6">
                {sections.map((section) => (
                  <div key={section.title}>
                    <h2 className="m-0 flex items-center gap-2 text-sm font-bold text-white">
                      <span className="text-accent">•</span> {section.title}
                    </h2>
                    <p className="mt-2 text-sm font-medium leading-relaxed text-[#cdd8e0]">
                      {section.content}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </div>
    </section>
  );
}

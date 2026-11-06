const rows = Array.from({ length: 9 });

export default function DashboardContentSkeleton() {
  return (
    <div
      className="space-y-6 animate-pulse"
      role="status"
      aria-live="polite"
      aria-label="Loading dashboard content"
    >
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-3">
          <div className="h-8 w-8 rounded-full bg-[#0a3452]" />
          <div className="h-6 w-40 rounded-md bg-[#0a3452]" />
        </div>

        <div className="flex items-center gap-4">
          <div className="h-10 w-44 rounded-xl bg-[#082842]" />
          <div className="h-10 w-28 rounded-xl bg-[#0a4b55]" />
        </div>
      </div>

      <div className="overflow-hidden rounded-2xl border border-dark-borderLight bg-dark-card">
        <div className="grid grid-cols-[60px_1fr_1.2fr_1fr_140px] gap-5 bg-[#032541] px-5 py-4">
          {Array.from({ length: 5 }).map((_, index) => (
            <div key={index} className="h-3 w-3/4 rounded bg-[#165073]" />
          ))}
        </div>

        {rows.map((_, index) => (
          <div
            key={index}
            className="grid min-h-16 grid-cols-[60px_1fr_1.2fr_1fr_140px] items-center gap-5 border-b border-dark-border px-5 last:border-b-0"
          >
            <div className="h-3 w-6 rounded bg-[#0a3452]" />
            <div className="h-9 w-14 rounded-lg bg-[#0a3452]" />
            <div className="h-3 w-24 rounded bg-[#0a3452]" />
            <div className="h-6 w-20 rounded-full bg-[#0a3452]" />
            <div className="flex gap-2">
              <div className="h-9 w-9 rounded-lg bg-[#0a3452]" />
              <div className="h-9 w-9 rounded-lg bg-[#0a3452]" />
              <div className="h-9 w-9 rounded-lg bg-[#0a3452]" />
            </div>
          </div>
        ))}

        <div className="flex h-16 items-center justify-center gap-2 bg-[#032541]">
          <div className="h-9 w-9 rounded-lg bg-[#0a4b55]" />
          <div className="h-9 w-9 rounded-lg bg-[#0a3452]" />
          <div className="h-9 w-9 rounded-lg bg-[#0a4b55]" />
        </div>
      </div>

      <span className="sr-only">Loading...</span>
    </div>
  );
}

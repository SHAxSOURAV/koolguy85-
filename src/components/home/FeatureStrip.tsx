import Image from "next/image";

const features = [
  {
    title: "Buddy Up",
    text: "Find local anglers and join fishing trips.",
    icon: "/icon/bodyup.svg",
    green: true,
  },
  {
    title: "Social Feed",
    text: "Share catches and connect with the community.",
    icon: "/icon/socialfeed.svg",
  },
  {
    title: "Live Maps",
    text: "View live reports, hazards, and fishing activity.",
    icon: "/icon/livemaps.svg",
    green: true,
  },
  {
    title: "Fish ID",
    text: "Identify fish instantly and view regulations.",
    icon: "/icon/fishid.svg",
  },
];

export function FeatureStrip() {
  return (
    <section className="border-b-2 border-accent bg-primary text-white">
      <div className="container mx-auto grid min-h-[220px] grid-cols-4 items-center px-6 max-[1100px]:grid-cols-2 max-[600px]:grid-cols-1 max-[600px]:px-3.5">
        {features.map(({ title, text, icon, green }, index) => (
          <article
            className={`flex min-h-40 flex-col items-center justify-center border-[#466076] px-[34px] text-center max-[1100px]:border-b max-[600px]:min-h-[180px] max-[600px]:border-r-0 ${index < features.length - 1 ? "border-r" : "border-r-0"} ${index % 2 === 1 ? "max-[1100px]:border-r-0" : ""}`}
            key={title}
          >
            <div
              className={`grid size-16 place-items-center rounded-[10px] ${green ? "bg-[#174d43]" : "bg-[#03476b]"}`}
            >
              <Image src={icon} alt={title} width={36} height={36} />
            </div>
            <h2 className="mt-[13px] mb-[7px] text-[17px] font-bold uppercase">{title}</h2>
            <p className="m-0 text-[13px] leading-[1.35] text-theme-muted">{text}</p>
          </article>
        ))}
      </div>
    </section>
  );
}

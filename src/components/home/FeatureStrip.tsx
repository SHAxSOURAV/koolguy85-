import Image from "next/image";

const features = [
  {
    title: "Social Feed",
    text: "Share catches and connect with the community.",
    icon: "/icon/socialfeed.svg",
  },
  {
    title: "Buddy Up",
    text: "Find local anglers and join fishing trips.",
    icon: "/icon/bodyup.svg",
    green: true,
  },
  {
    title: "Maps",
    text: "Live reports, location alerts, saved spots, and easy sharing.",
    icon: "/icon/livemaps.svg",
  },
  {
    title: "Fish ID",
    text: "Identify fish instantly and view regulations.",
    icon: "/icon/fishid.svg",
    green: true,
  },
];

export function FeatureStrip() {
  return (
    <section className="border-b-2 border-[#00aeef] bg-primary text-white">
      <div className="container mx-auto grid min-h-[208px] grid-cols-4 items-stretch px-6 max-[1100px]:grid-cols-2 max-[600px]:grid-cols-1 max-[600px]:px-3.5">
        {features.map(({ title, text, icon, green }, index) => (
          <article
            className={`relative flex min-h-[208px] flex-col items-center justify-center px-8 text-center max-[1100px]:border-b max-[1100px]:border-[#31516b] max-[600px]:min-h-[180px] ${index < features.length - 1 ? "after:absolute after:top-[18px] after:right-0 after:bottom-[27px] after:w-px after:bg-[#31516b] after:content-['']" : ""} ${index % 2 === 1 ? "max-[1100px]:after:hidden" : ""} max-[600px]:after:hidden`}
            key={title}
          >
            <div
              className={`grid size-16 place-items-center rounded-[10px] ${green ? "bg-[#174d43]" : "bg-[#03476b]"}`}
            >
              <Image src={icon} alt={title} width={36} height={36} />
            </div>
            <h2 className="mt-[13px] mb-[7px] text-[17px] font-extrabold uppercase">{title}</h2>
            <p
              className={`m-0 max-w-[245px] text-[16px] leading-[1.25] font-bold ${green ? "text-[#9cdb18]" : "text-[#00aeef]"}`}
            >
              {text}
            </p>
          </article>
        ))}
      </div>
    </section>
  );
}

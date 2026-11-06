import Image from "next/image";

const apps = [
  {
    title: "Social Feed",
    text: "See what's biting, share catches, and connect.",
    image: "/images/app-in-action/socialfeed.png",
    color: "text-[#00aeef]",
  },
  {
    title: "Buddy Up",
    text: "Create trips, invite anglers, or join local fishing buddies.",
    image: "/images/app-in-action/buddyup.png",
    color: "text-gradient-g1",
  },
  {
    title: "Maps",
    text: "Real-time hazard reports & save fishing spots.",
    image: "/images/app-in-action/livemaps.png",
    color: "text-[#00aeef]",
  },
  {
    title: "Fish ID",
    text: "Snap a photo and identify fish instantly with Fish ID.",
    image: "/images/app-in-action/fishid.png",
    color: "text-gradient-g1",
  },
];

export function AppShowcase() {
  return (
    <section className="bg-white py-16 max-[600px]:py-10" id="app">
      <div className="container mx-auto px-6 max-[600px]:px-4">
        <div className="mb-12 flex items-center justify-center gap-6 max-[600px]:gap-3" data-aos="fade-up">
          <span className="h-[2px] w-36 bg-gradient-g1 max-[1100px]:w-20 max-[600px]:w-8 shrink-0" />
          <h2 className="m-0 text-[32px] font-black tracking-tight text-[#081c2a] uppercase max-[600px]:text-center max-[600px]:text-2xl">
            See the app in action
          </h2>
          <span className="h-[2px] w-36 bg-gradient-g1 max-[1100px]:w-20 max-[600px]:w-8 shrink-0" />
        </div>

        <div className="grid grid-cols-4 gap-6 max-[1100px]:grid-cols-2 max-[600px]:grid-cols-1">
          {apps.map((app, index) => (
            <article
              data-aos="fade-up"
              data-aos-delay={index * 100}
              className="flex flex-col items-center rounded-2xl bg-[#f4f6f8] px-5 pt-7 pb-4 text-center hover:shadow-xl duration-500 transition-all max-[600px]:mx-auto max-[600px]:w-full max-[600px]:max-w-[340px]"
              key={app.title}
            >
              <h3 className={`m-0 text-xl font-black uppercase tracking-wide ${app.color}`}>
                {app.title}
              </h3>
              <p className="mt-2 max-w-[245px] mb-4 text-[16px] leading-[1.25] font-bold text-[#4a5568]">
                {app.text}
              </p>
              <div className="relative w-full flex justify-center mt-auto ">
                <Image
                  src={app.image}
                  alt={`${app.title} screen mockup`}
                  width={300}
                  height={560}
                  className="h-auto w-[260px] object-contain drop-shadow-[0_12px_24px_rgba(0,0,0,0.14)]"
                />
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}


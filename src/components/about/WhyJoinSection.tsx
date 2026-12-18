import Image from "next/image";
import { ShieldAlert } from "lucide-react";
import { whyJoinItems } from "./whyJoinData";

export function WhyJoinSection() {
  const columns = [whyJoinItems.slice(0, 5), whyJoinItems.slice(5)];

  return (
    <section className="bg-white py-16 text-[#0e2433] max-[600px]:py-10">
      <div className="container mx-auto px-6 max-[600px]:px-4">
        <div className="mb-12 text-center" data-aos="fade-up">
          <div className="mb-4 flex items-center justify-center gap-3.5">
            <span className="h-[2px] w-[76px] bg-gradient-g1 max-[600px]:w-12" />
            <span className="text-lg leading-none font-bold text-gradient-g1 uppercase max-[600px]:text-sm">
              WHY JOIN
            </span>
            <span className="h-[2px] w-[76px] bg-gradient-g1 max-[600px]:w-12" />
          </div>
          <h2 className="m-0 text-5xl leading-none font-black uppercase tracking-tight max-[600px]:text-4xl">
            <span className="text-[#00aeef]">REEL</span>
            <span className="text-gradient-g1">CIRCLE?</span>
          </h2>
          <p className="mt-4 text-lg leading-tight font-bold text-black max-[600px]:text-base">
            More Than an App. It&rsquo;s a Community.
          </p>
          <p className="mx-auto mt-2 max-w-[520px] text-lg leading-snug font-medium text-[#171717]">
            Connect with experienced anglers, share knowledge, and learn through hands - on fishing experiences while building lasting friendships.
          </p>
        </div>

        <div className="relative grid grid-cols-2 gap-x-12 max-[1100px]:grid-cols-1">
          <span
            aria-hidden="true"
            className="absolute top-0 bottom-0 left-1/2 w-px -translate-x-1/2 bg-[#e5e9ec] max-[1100px]:hidden"
          />
          {columns.map((items, columnIndex) => (
            <div
              key={columnIndex}
              className={
                columnIndex === 0
                  ? "flex flex-col pr-12 max-[1100px]:pr-0"
                  : "flex flex-col pl-4 max-[1100px]:pl-0"
              }
            >
              {items.map((item, index) => (
                <div
                  key={item.id}
                  data-aos="fade-up"
                  data-aos-delay={index * 60}
                  className={`flex items-start gap-4 py-5 ${index < items.length - 1 ? "border-b border-[#e5e9ec]" : ""}`}
                >
                  <Image
                    src={item.image}
                    alt={item.title}
                    width={240}
                    height={150}
                    className="h-[135px] w-[215px] max-[1100px]:h-[110px] max-[1100px]:w-[180px] max-[600px]:h-[85px] max-[600px]:w-[130px] shrink-0 rounded-xl object-cover shadow-md"
                  />
                  <span className="mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full bg-gradient-g1 text-xs font-black text-white">
                    {item.id}
                  </span>
                  <div>
                    <h3 className="m-0 text-[13px] leading-snug font-black text-[#081c2a] uppercase">
                      {item.title}
                    </h3>
                    <p className="mt-1.5 text-md leading-relaxed font-medium text-[#5c6b73]">
                      {item.text}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          ))}
        </div>

        <div
          className="mx-auto mt-10 flex max-w-[680px] flex-col items-center text-center"
          data-aos="fade-up"
        >
          <span className="flex size-8 items-center justify-center rounded-lg bg-[#fff1d8] text-[#f5a000]">
            <ShieldAlert size={18} strokeWidth={1.8} aria-hidden="true" />
          </span>
          <p className="mt-2 text-[13px] leading-[1.25] font-medium text-[#171717] max-[600px]:text-xs">
            Knowledge and experience are shared by members of the Marine Social Navigation community
            <br className="max-[600px]:hidden" /> through fishing trips, conversations, and time
            on the water.
          </p>
        </div>
      </div>
    </section>
  );
}

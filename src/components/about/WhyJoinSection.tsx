import Image from "next/image";
import { whyJoinItems } from "./whyJoinData";

export function WhyJoinSection() {
  const col1 = whyJoinItems.slice(0, 6);
  const col2 = whyJoinItems.slice(6, 12);

  return (
    <section className="bg-white py-16 text-[#0e2433] max-[600px]:py-10">
      <div className="container mx-auto px-6 max-[600px]:px-4">
        <div className="mb-12 text-center" data-aos="fade-up">
          <div className="mb-2 flex items-center justify-center gap-3">
            <span className="h-[2px] w-12 bg-gradient-g1" />
            <span className="text-xs font-black tracking-widest text-gradient-g1 uppercase">
              WHY JOIN
            </span>
            <span className="h-[2px] w-12 bg-gradient-g1" />
          </div>
          <h2 className="m-0 text-5xl font-black uppercase tracking-tight max-[600px]:text-3xl">
            <span className="text-[#00aeef]">REEL</span>
            <span className="text-gradient-g1">CIRCLE?</span>
          </h2>
          <p className="mt-3 mx-auto max-w-xl text-sm font-semibold text-[#5c6b73]">
            Join a growing community of anglers who help each other share knowledge, and make
            every fishing trip better
          </p>
        </div>

        <div className="grid grid-cols-2 gap-x-12 max-[1100px]:grid-cols-1">
          {/* Left Column */}
          <div className="flex flex-col border-r border-[#e5e9ec] pr-12 max-[1100px]:border-r-0 max-[1100px]:pr-0">
            {col1.map((item, index) => (
              <div
                key={item.id}
                data-aos="fade-up"
                data-aos-delay={index * 60}
                className={`flex items-start gap-4 py-5 ${index < col1.length - 1 ? "border-b border-[#e5e9ec]" : ""}`}
              >
                <Image
                  src="/images/service/Battle Details.png"
                  alt={item.title}
                  width={240}
                  height={150}
                  className="h-[135px] w-[215px] max-[1100px]:w-[180px] max-[1100px]:h-[110px] max-[600px]:w-[130px] max-[600px]:h-[85px] shrink-0 rounded-xl object-cover shadow-md"
                />
                <span className="mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full bg-gradient-g1 text-xs font-black text-white">
                  {item.id}
                </span>
                <div>
                  <h3 className="m-0 text-[14px] font-black uppercase leading-snug text-[#081c2a]">
                    {item.title}
                  </h3>
                  <p className="mt-1.5 text-xs font-medium leading-relaxed text-[#5c6b73]">
                    {item.text}
                  </p>
                </div>
              </div>
            ))}
          </div>

          {/* Right Column */}
          <div className="flex flex-col pl-4 max-[1100px]:pl-0 max-[1100px]:mt-0">
            {col2.map((item, index) => (
              <div
                key={item.id}
                data-aos="fade-up"
                data-aos-delay={index * 60}
                className={`flex items-start gap-4 py-5 ${index < col2.length - 1 ? "border-b border-[#e5e9ec]" : ""}`}
              >
                <Image
                  src="/images/service/Battle Details.png"
                  alt={item.title}
                  width={240}
                  height={150}
                  className="h-[135px] w-[215px] max-[1100px]:w-[180px] max-[1100px]:h-[110px] max-[600px]:w-[130px] max-[600px]:h-[85px] shrink-0 rounded-xl object-cover shadow-md"
                />
                <span className="mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full bg-gradient-g1 text-xs font-black text-white">
                  {item.id}
                </span>
                <div>
                  <h3 className="m-0 text-[13px] font-black uppercase leading-snug text-[#081c2a]">
                    {item.title}
                  </h3>
                  <p className="mt-1.5 text-xs font-medium leading-relaxed text-[#5c6b73]">
                    {item.text}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}


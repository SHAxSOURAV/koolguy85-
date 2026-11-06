"use client";

import Image from "next/image";
import { useEffect, useState } from "react";

const COUNTDOWN_DAYS = 35;

export function CountdownBanner() {
  const [left, setLeft] = useState({ days: COUNTDOWN_DAYS, hours: 0, min: 0, sec: 0 });

  useEffect(() => {
    const launchTime = Date.now() + COUNTDOWN_DAYS * 24 * 60 * 60 * 1000;

    const tick = () => {
      const d = Math.max(0, launchTime - Date.now());
      setLeft({
        days: Math.floor(d / 86400000),
        hours: Math.floor(d / 3600000) % 24,
        min: Math.floor(d / 60000) % 60,
        sec: Math.floor(d / 1000) % 60,
      });
    };
    tick();
    const timer = window.setInterval(tick, 1000);
    return () => window.clearInterval(timer);
  }, []);

  return (
    <section className="bg-primary text-white">
      <div
        className="container mx-auto flex min-h-[145px] items-center justify-between px-6 max-[1100px]:flex-col max-[1100px]:gap-5 max-[1100px]:py-8 max-[600px]:px-3.5"
        data-aos="fade-up"
      >
        <div className="flex items-center gap-[22px] uppercase">
          <Image
            src="/icon/calendar.svg"
            alt="Calendar"
            width={48}
            height={48}
            className="size-12 max-[600px]:size-10"
          />
          <p className="text-xl leading-[1.5] font-extrabold max-[600px]:text-base">
            The ultimate fishing app is
            <br />
            <strong className="text-gradient-g1">coming soon.</strong>
          </p>
        </div>
        <div className="flex gap-3.5 max-[600px]:w-full max-[600px]:justify-center max-[600px]:gap-1.5">
          {Object.entries(left).map(([label, value]) => (
            <div
              className="grid size-[90px] place-content-center rounded-[15px] border border-white/20 bg-primary-light text-center max-[600px]:h-[78px] max-[600px]:w-[72px]"
              key={label}
            >
              <b className="text-[30px] text-gradient-g1 max-[600px]:text-2xl">{value}</b>
              <span className="text-[11px] font-bold text-gradient-g1 capitalize">
                {label === "min"
                  ? "Min"
                  : label === "sec"
                    ? "Sec"
                    : label[0].toUpperCase() + label.slice(1)}
              </span>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

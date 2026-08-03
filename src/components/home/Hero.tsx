"use client";

import { useEffect, useState } from "react";
import Image from "next/image";
import { CustomButton } from "@/components/ui/CustomButton";

const bannerImages = [
  "/images/banner/firstbanner.png",
  "/images/banner/banner2.png",
  "/images/banner/secondbanner.png",
];

export function Hero() {
  const [currentSlide, setCurrentSlide] = useState(0);
  const [prevSlide, setPrevSlide] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setPrevSlide(currentSlide);
      setCurrentSlide((prev) => (prev + 1) % bannerImages.length);
    }, 5000);
    return () => clearInterval(timer);
  }, [currentSlide]);

  return (
    <section className="bg-primary relative min-h-[calc(100svh-120px)] w-full overflow-hidden border-b-2 border-accent text-white max-[1100px]:min-h-[calc(100svh-92px)] max-[600px]:min-h-[calc(100svh-76px)] flex items-center py-10">
      {bannerImages.map((src, index) => {
        const isCurrent = index === currentSlide;
        const isPrev = index === prevSlide;
        return (
          <div
            key={index}
            className="absolute inset-0"
            style={{
              clipPath: isCurrent ? "inset(0 0% 0 0)" : isPrev ? "inset(0 0 0 0)" : "inset(0 100% 0 0)",
              opacity: isCurrent || isPrev ? 1 : 0,
              transition: isCurrent
                ? "clip-path 1300ms cubic-bezier(0.4, 0, 0.2, 1), opacity 600ms ease-in-out"
                : "none",
              zIndex: isCurrent ? 2 : isPrev ? 1 : 0,
            }}
          >
            <Image
              src={src}
              alt={`Anglers heading offshore at sunset ${index + 1}`}
              fill
              priority={index === 0}
              className="object-cover object-center max-[600px]:object-top"
            />
          </div>
        );
      })}
      <div className="absolute inset-0 z-[5] bg-[linear-gradient(90deg,rgba(0,20,36,0.62)_0%,rgba(0,24,44,0.36)_45%,rgba(0,15,28,0.04)_80%)] max-[600px]:bg-[linear-gradient(180deg,rgba(0,24,42,0.78)_0%,rgba(0,24,42,0.48)_52%,rgba(0,18,32,0.12)_100%)]" />
      <div className="container relative z-[10] mx-auto grid h-full grid-cols-[1.1fr_1fr] items-center px-6 max-[1100px]:grid-cols-1 max-[1100px]:gap-8 max-[600px]:px-4">
        <div className="z-[2] max-w-[560px]" data-aos="fade-right">
          <h1 className="m-0 text-[56px] font-black leading-none tracking-normal uppercase max-[1100px]:text-5xl max-[600px]:text-4xl">
            <span className="block text-white">Join the circle</span>
            <span className="block mt-2 text-gradient-g1">Start fishing</span>
          </h1>

          <div className="mt-7 flex items-center gap-4 text-[#d3dde2] text-base font-semibold max-[600px]:flex-wrap max-[600px]:gap-2">
            <i className="h-1 w-14 rounded-full bg-accent max-[600px]:hidden shrink-0" />
            <span className="flex items-center gap-2 border-r border-[#72828c] pr-4">
              <Image src="/icon/user.svg" alt="Connect" width={18} height={18} />
              Connect
            </span>
            <span className="flex items-center gap-2 border-r border-[#72828c] pr-4">
              <Image src="/icon/fish.svg" alt="Fish" width={18} height={12} />
              Fish
            </span>
            <span className="flex items-center gap-2">
              <Image src="/icon/location.svg" alt="Explore" width={14} height={18} />
              Explore
            </span>
          </div>

          <p className="mt-5 max-w-[460px] text-base leading-relaxed text-[#d4dce0] max-[600px]:text-sm">
            ReelCircle Fishing connects anglers, builds fishing buddies, and helps you make every
            trip your best one yet.
          </p>

          <div className="mt-7 flex items-center gap-4 max-[600px]:flex-wrap">
            <CustomButton
              variant="gradient"
              icon={<Image src="/icon/calendar.svg" alt="" width={18} height={18} />}
            >
              Coming Soon
            </CustomButton>
            <CustomButton
              variant="secondary"
              icon={<Image src="/icon/play.svg" alt="" width={16} height={16} />}
            >
              See The App
            </CustomButton>
          </div>

          <p className="mt-8 flex items-center gap-2.5 text-sm font-semibold text-[#c4d0d6]">
            <Image src="/icon/verify.svg" alt="Verified" width={20} height={22} />
            Built By Anglers For Anglers
          </p>
        </div>

        <div className="relative flex justify-end max-[1100px]:justify-center">
          <Image
            src="/images/banner/mobile.png"
            alt="ReelCircle Fish ID and community app screens"
            width={768}
            height={768}
            priority
            sizes="(max-width: 600px) 340px, (max-width: 1100px) 430px, 560px"
            className="h-auto w-[min(100%,540px)] drop-shadow-[0_25px_40px_rgba(0,0,0,.45)] max-[1100px]:w-[420px] max-[600px]:w-[320px]"
          />
        </div>
      </div>
    </section>
  );
}



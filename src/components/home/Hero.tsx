import Image from "next/image";

export function Hero() {
  return (
    <section className="bg-primary relative min-h-[calc(100svh-120px)] w-full overflow-hidden border-b-2 border-accent text-white max-[1100px]:min-h-[calc(100svh-92px)] max-[600px]:min-h-[calc(100svh-76px)] flex items-center py-10">
      <Image
        src="/images/banner/firstbanner.png"
        alt="Anglers heading offshore at sunset"
        fill
        priority
        className="object-cover object-center max-[600px]:object-top"
      />
      <div className="absolute inset-0 z-[5] bg-[linear-gradient(90deg,rgba(0,18,32,0.84)_0%,rgba(0,21,39,0.68)_70%,rgba(0,13,25,0.3)_95%)] max-[600px]:bg-[linear-gradient(180deg,rgba(0,21,38,0.9)_0%,rgba(0,21,38,0.67)_52%,rgba(0,15,28,0.3)_100%)]" />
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

          <p className="mt-5 max-w-[400px] text-base leading-relaxed text-[#d4dce0] max-[600px]:text-sm">
            Connect with local anglers, join fishing trips, and explore new waters.
          </p>

          <div className="mt-5">
            <p className="m-0 text-4xl font-bold text-[#7ec90f]">Coming Soon</p>
            <div className="mt-6 flex items-center gap-3">
              <a
                href="https://www.apple.com/app-store/"
                target="_blank"
                rel="noopener noreferrer"
                aria-label="Download Marine Social Navigation on the App Store"
                className="flex h-12 min-w-[142px] items-center gap-2 rounded-lg border border-white/35 bg-black px-3 text-white transition-transform hover:-translate-y-0.5"
              >
                <Image src="/icon/app-store.svg" alt="" width={28} height={28} />
                <span className="leading-none">
                  <small className="block text-[8px] font-medium">Download on the</small>
                  <strong className="mt-1 block text-sm font-semibold">App Store</strong>
                </span>
              </a>
              <a
                href="https://play.google.com/store"
                target="_blank"
                rel="noopener noreferrer"
                aria-label="Get Marine Social Navigation on Google Play"
                className="flex h-12 min-w-[142px] items-center gap-2 rounded-lg border border-white/35 bg-black px-3 text-white transition-transform hover:-translate-y-0.5"
              >
                <Image src="/icon/play-store.svg" alt="" width={28} height={28} />
                <span className="leading-none">
                  <small className="block text-[8px] font-medium uppercase">Get it on</small>
                  <strong className="mt-1 block text-sm font-semibold">Google Play</strong>
                </span>
              </a>
            </div>
          </div>

          <p className="mt-8 flex items-center gap-2.5 text-sm font-semibold text-[#c4d0d6]">
            <Image src="/icon/verify.svg" alt="Verified" width={20} height={22} />
            Built By Anglers For Anglers
          </p>
        </div>

        <div className="relative flex justify-end max-[1100px]:justify-center">
          <Image
            src="/images/banner/mobile.png"
            alt="Marine Social Navigation Fish ID and community app screens"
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

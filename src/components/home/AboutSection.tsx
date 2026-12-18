import Image from "next/image";

export function AboutSection() {
  return (
    <section className="relative w-full overflow-hidden bg-primary text-white py-20 pb-36 max-[1100px]:py-16 max-[600px]:py-12 min-h-[80vh] flex items-center" id="about">
      <Image
        src="/images/banner/secondbanner.png"
        alt="Anglers on boat cruising past lighthouse at sunset"
        fill
        priority
        className="object-cover object-center"
      />
      <div className="absolute inset-0 z-[5] bg-[linear-gradient(90deg,rgba(0,18,32,0.84)_0%,rgba(0,21,39,0.68)_70%,rgba(0,13,25,0.3)_95%)] max-[600px]:bg-[linear-gradient(180deg,rgba(0,21,38,0.9)_0%,rgba(0,21,38,0.67)_52%,rgba(0,15,28,0.3)_100%)]" />

      <div className="container relative z-10 mx-auto px-6 max-[600px]:px-4">
        <div className="max-w-[620px]">
          <h1 className="m-0 text-[52px] font-black leading-tight uppercase max-[1100px]:text-4xl max-[600px]:text-3xl">
            <span className="block text-accent mb-2 text-2xl">
              ABOUT Marine Social Navigation
            </span>
            <span className="block text-white">JOIN THE CIRCLE</span>
            <span className="block mt-1 text-gradient-g1">START FISHING</span>
          </h1>
          <p className="mt-6 text-base leading-relaxed text-[#d4dce0] font-medium max-[600px]:text-sm">
            Marine Social Navigation is more than a fishing app-it's a community built to help anglers connect, learn, and spend more time on the water. Whether you're new to fishing or have years of experience, you'll find opportunities to improve your skills, meet local anglers, and discover new places to fish.
          </p>
        </div>
      </div>

      <div className="absolute bottom-0 left-0 right-0 z-10 w-full overflow-hidden leading-none pointer-events-none">
        <svg
          className="relative block w-full h-[65px] max-[600px]:h-[35px]"
          viewBox="0 0 1200 120"
          preserveAspectRatio="none"
        >
          <path
            d="M0,95 Q600,15 1200,95 L1200,120 L0,120 Z"
            fill="#ffffff"
          />
        </svg>
      </div>
    </section>
  );
}

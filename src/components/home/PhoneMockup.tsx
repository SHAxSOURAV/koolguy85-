import Image from "next/image";

const pins = [
  "top-[30px] left-[30px]",
  "top-20 right-5",
  "top-[150px] left-[90px]",
  "right-10 bottom-[35px]",
  "top-[200px] left-[25px]",
];

export function PhoneMockup({
  type = "feed",
  className = "",
}: {
  type?: string;
  className?: string;
}) {
  const title =
    type === "map"
      ? " MAPS"
      : type === "fish"
        ? "FISH ID"
        : type === "buddy"
          ? "BUDDY UP"
          : "COMMUNITY";
  return (
    <div
      className={`phone-shell relative h-[420px] w-[205px] flex-none overflow-hidden rounded-[34px] bg-[linear-gradient(140deg,#999,#252525_25%,#111_75%,#aaa)] p-[7px] text-white shadow-[0_14px_30px_rgba(0,0,0,.35)] ${className}`}
    >
      <div className="absolute top-[13px] left-1/2 z-[3] h-[17px] w-[76px] -translate-x-1/2 rounded-[13px] bg-[#090909]" />
      <div className="relative h-full overflow-hidden rounded-[28px] bg-[linear-gradient(#07446d,var(--primary))] px-2.5 pt-8 pb-[35px]">
        <div className="flex justify-between text-[10px] text-white">
          <b>
            REEL<span className="text-accent">CIRCLE</span>
          </b>
        </div>
        <div className="my-3 text-center text-[9px] font-extrabold">{title}</div>
        {type === "map" ? (
          <div className="relative h-[285px] overflow-hidden rounded-lg bg-[linear-gradient(25deg,#8bd4c4,#cbe5b5)]">
            <i className="absolute top-[-20px] left-[50px] h-[340px] w-[55px] -rotate-[18deg] bg-[#71b7da]" />
            <i className="absolute top-[-20px] left-[125px] h-[340px] w-3.5 rotate-[30deg] bg-[#71b7da]" />
            {pins.map((position, n) => (
              <Image key={n} src="/icon/location.svg" alt="" width={16} height={16} className={`absolute z-[2] ${position}`} />
            ))}
          </div>
        ) : type === "fish" ? (
          <>
            <div className="rounded-lg bg-[linear-gradient(130deg,#9bd915,#68b818)] px-2 py-[18px] text-center text-white [&_small]:mt-[3px] [&_small]:block [&_small]:text-[#adbec9]">
              <Image src="/icon/fish.svg" alt="" width={30} height={20} className="mx-auto mb-1.5" />
              <b>TAKE PHOTO</b>
              <small>Identify your catch instantly</small>
            </div>
            <div className="mt-2.5 rounded-lg bg-[#075087] px-2 py-[15px] text-[8px]">
              UPLOAD PHOTO
            </div>
            <div className="mt-2.5 rounded-lg border border-[#3a6b85] bg-[#063958] px-2 py-[15px] text-[8px]">
              TIPS FOR BEST RESULTS
            </div>
          </>
        ) : (
          <div className="grid gap-2">
            {[1, 2, 3].map((n) => (
              <div
                className="flex gap-2 rounded-lg bg-surface-muted px-[7px] py-2.5 text-[7px] [&_small]:mt-[3px] [&_small]:block [&_small]:text-[#adbec9]"
                key={n}
              >
                <div className="h-[38px] w-[38px] rounded-md bg-[linear-gradient(140deg,#e6a15b,#077ea5)]" />
                <div>
                  <b>{type === "buddy" ? "Local fishing trip" : "Fresh catch today"}</b>
                  <small>Sunnyvale, California</small>
                </div>
              </div>
            ))}
          </div>
        )}
        <div className="absolute right-0 bottom-0 left-0 flex justify-around bg-primary-soft px-[5px] py-2.5 text-[#a7b9c3]">
          <Image src="/icon/user.svg" alt="" width={13} height={13} />
          <Image src="/icon/location.svg" alt="" width={13} height={13} />
          <Image src="/icon/fish.svg" alt="" width={13} height={13} />
        </div>
      </div>
    </div>
  );
}


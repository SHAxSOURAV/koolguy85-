import { AppShowcase } from "@/components/home/AppShowcase";
import { CountdownBanner } from "@/components/home/CountdownBanner";
import { FeatureStrip } from "@/components/home/FeatureStrip";
import { Hero } from "@/components/home/Hero";

export default function HomePage() {
  return (
    <>
      <Hero />
      <FeatureStrip />
      <AppShowcase />
      <CountdownBanner />
    </>
  );
}




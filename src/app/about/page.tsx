import { WhyJoinSection } from "@/components/about/WhyJoinSection";
import { AboutSection } from "@/components/home/AboutSection";

export const metadata = {
  title: "About Us | ReelCircle Fishing",
  description: "Learn more about ReelCircle Fishing - built by anglers for anglers.",
};

export default function AboutPage() {
  return (
    <main>
      <AboutSection />
      <WhyJoinSection />
    </main>
  );
}


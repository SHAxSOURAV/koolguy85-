import { WhyJoinSection } from "@/components/about/WhyJoinSection";
import { AboutSection } from "@/components/home/AboutSection";

export const metadata = {
  title: "About Us | Marine Social Navigation",
  description: "Learn more about Marine Social Navigation - built by anglers for anglers.",
};

export default function AboutPage() {
  return (
    <main>
      <AboutSection />
      <WhyJoinSection />
    </main>
  );
}

